#!/bin/bash
# SPDX-License-Identifier: Apache-2.0
# Run the real replay driver and grouping helpers with a stand-in for AnTT.
set -euo pipefail
export LC_ALL=C
tests=$(realpath "$(dirname "$0")")
root=$(realpath "${RATTLE_ROOT:-$tests/../rattle}")
work=$(mktemp -d --tmpdir="$(realpath "${TMPDIR:-/tmp}")")
trap 'rm -rf -- "$work"' EXIT
cd "$work"
unset RATTLE_BOOTSTRAP_SPLIT_MIR SOURCE_BYTES
export RATTLE_ROOT=$work TMPDIR=tmp room=9GiB
mkdir -p tmp bootstrap reference/stage0 build/cargo/release build/stage1/bootstrap.work/src
cp "$root/bootstrap/modules.sh" bootstrap/
cp "$root/reference/stage0/group-ends.sh" reference/stage0/
touch reference/stage0/imports

# Nine crates leave a one-crate final group at every supported width.
original=build/stage1/bootstrap.work
echo '{"mounts":{}}' > "$original/antt-project.json"
printf 'lib%d\n' {1..9} > build/stage1/bootstrap.crates
touch "$original"/src/{Crate_lib{1..9},Every}.antt
echo '(1 ∷ 2 ∷ [])' > "$original/Ends"
cat > build/cargo/release/antt <<'SH'
#!/bin/bash
set -euo pipefail
action=$1
caps=()
module=
while (($#)); do
  case $1 in
    --process-memory) caps+=("$2"); shift ;;
    src/*.antt) module=$1 ;;
  esac
  shift
done
call=${PWD##*/}/${module##*/}
echo "$action $call ${caps[*]:-none}" >> "$RATTLE_ROOT/calls"
[[ -f $module ]]
if [[ $fault == "$call" ]]; then echo "refused $module" >&2; exit 3; fi
cache=$ANTT_CACHE_DIR/lib.oantt
if [[ $action == check ]]; then
  [[ ! -e $cache ]]
  if [[ $module == src/LoadCrate_* ]]; then
    name=${module#src/Load}
    name=${name%.antt}
    grep -Fxq "pub mod Load$name" src/Lib.antt
    [[ $(<"$module") = "from Build.$name use value as $name" ]]
    if [[ $fault != "missing-$name" ]]; then echo ready > "$ANTT_CACHE_DIR/Build.$name.oantt"; fi
    exit 0
  fi
  cmp "$RATTLE_ROOT/build/stage1/bootstrap.work/src/Crate_lib1.antt" src/Crate_lib1.antt
  # Every imported part must be copied and registered exactly once.
  # Retained files of other layouts and unrelated crates stay behind.
  for prefix in Left Right Header First Second Third Fourth; do
    for crate in lib1 lib2 lib3; do
      part=${prefix}Crate_$crate
      if [[ " $expected_parts " == *" $part "* ]]; then
        cmp "$RATTLE_ROOT/build/stage1/bootstrap.work/src/$part.antt" "src/$part.antt"
        [[ $(grep -Fxc "pub mod $part" src/Lib.antt) = 1 ]]
      else
        [[ ! -e src/$part.antt ]]
        if grep -Fxq "pub mod $part" src/Lib.antt; then exit 1; fi
      fi
    done
  done
  echo seed > "$cache"
  if [[ $fault == empty ]]; then : > "$cache"; fi
  exit 0
fi

# Mutating the warm file catches both a shared cache and a hard link.
[[ $action == nf ]]
case $call in
  whole/StepEnds.antt|grouped/StepGroupEnds0.antt)
    [[ $(< "$cache") == seed ]]
    echo used > "$cache" ;;
  *) [[ $(< "$cache") == used ]] ;;
esac
[[ $(< ../seed/lib.oantt) == seed ]]
if [[ $call == grouped/* ]]; then
  sed -n '/^from Build\./p; /^value = /p' "$module" >> "$RATTLE_ROOT/layout"
fi
if [[ $fault == "change-$call" ]]; then echo '(1 ∷ 3 ∷ [])'; else echo '(1 ∷ 2 ∷ [])'; fi
SH
chmod +x build/cargo/release/antt
export expected_parts=

run() {
  local problem=$1
  shift
  : > calls
  : > layout
  status=0
  fault=$problem bash "$tests/bootstrap_batches.sh" "$@" > result 2> errors || status=$?
}

fail() {
  echo "Replay check failed (status $status) $*" >&2
  cat calls result errors >&2
  exit 1
}

# Compare generated imports and expressions as well as the call order.
expected_groups() {
  local width=$1 cap=$2 i first every final part parts=() joined=
  for i in {1..9}; do
    if (((i - 1) % width == 0)); then
      first=$i
      every='(λ _. no_item)'
    fi
    echo "from Build.Crate_lib$i use value as Crate_lib$i"
    every="(then_named $every Crate_lib$i)"
    if ((i % width == 0 || i == 9)); then
      final=false
      if ((i == 9)); then final=true; fi
      echo "value = group_ends 6000 Crate_lib$first $final (items_of $every Crate_lib$i)"
      parts+=("GroupEnds${#parts[@]}")
    fi
  done
  for part in "${parts[@]}"; do
    echo "nf grouped/Step$part.antt $cap" >> expected
    echo "from Build.$part use value as $part"
    joined+="$part ++ "
  done
  echo "nf grouped/StepEnds.antt $cap" >> expected
  echo "value = ${joined}[]"
}

accepted() {
  local mode=$1 cap=$2 width=$3 i
  shift 3
  run ok "$@"
  [[ $status == 0 ]] || fail "$@"
  : > expected
  if [[ " $* " == *" --prewarm crate "* ]]; then
    for i in {1..9}; do echo "check project/LoadCrate_lib$i.antt $cap" >> expected; done
    [[ $(grep -c '^src/LoadCrate_.*\.antt 0 ' result) = 9 ]] || fail "$@"
  fi
  echo "check project/Every.antt $cap" >> expected
  if [[ $mode != grouped ]]; then echo "nf whole/StepEnds.antt $cap" >> expected; fi
  if [[ $mode != whole ]]; then
    expected_groups "$width" "$cap" > expected-layout
    diff -u expected-layout layout || fail "$@"
  fi
  [[ $(grep -Ec '^src/Every\.antt 0 [0-9]+ [0-9.]+$' result) = 1 ]] || fail "$@"
  [[ $(grep -c '^src/Step' result) = $(grep -c '^nf ' expected) ]] || fail "$@"
  diff -u expected calls || fail "$@"
  if [[ $mode == both ]]; then
    grep -Fxq 'Both plans match the saved normal form.' result || fail "$@"
  else
    grep -Fxq "The $mode plan matches the saved normal form." result || fail "$@"
    if grep -Fq 'Both plans' result; then fail "$@"; fi
  fi
}

accepted grouped 4GiB 8 --planner grouped --process-memory 4GiB
accepted whole 1024MiB 8 --process-memory 1024MiB --planner whole
accepted both none 8
accepted both 1GiB 8 --process-memory 1GiB
accepted whole none 8 --planner whole
accepted grouped none 8 --planner grouped
accepted both 1GiB 1 --group-width 1 --process-memory 1GiB
accepted grouped none 2 --planner grouped --group-width 2
accepted grouped 4GiB 4 --group-width 4 --process-memory 4GiB --planner grouped
accepted both none 8 --group-width 8 --prewarm all
accepted both 2304MiB 4 --prewarm crate --group-width 4 --process-memory 2304MiB

rejected() {
  local problem=$1 count=$2
  shift 2
  run "$problem" "$@"
  [[ $status != 0 && $(wc -l < calls) == "$count" ]] || fail "$problem" "$@"
  if grep -Fq 'saved normal form.' result; then fail "$problem" "$@"; fi
}

rejected project/Every.antt 1
grep -Eq '^src/Every\.antt 3 [0-9]+ [0-9.]+$' errors || fail prewarm
rejected empty 1
rejected project/LoadCrate_lib4.antt 4 --prewarm crate
rejected missing-Crate_lib3 3 --prewarm crate
rejected project/Every.antt 10 --prewarm crate
rejected whole/StepEnds.antt 2
rejected grouped/StepGroupEnds1.antt 3 --planner grouped --process-memory 1GiB
rejected grouped/StepEnds.antt 4 --planner grouped
rejected change-whole/StepEnds.antt 2 --planner whole
rejected change-grouped/StepEnds.antt 5
rejected grouped/StepGroupEnds3.antt 5 --planner grouped --group-width 2
# evaluate reports 255 to its caller. Keep the checker status on the row.
[[ $status == 255 ]] || fail planner-status
grep -Fxq 'refused src/StepGroupEnds3.antt' errors || fail planner-diagnostic
for i in 0 1 2; do
  [[ $(grep -Ec "^src/StepGroupEnds$i\\.antt 0 [0-9]+ [0-9.]+$" result) == 1 ]] || fail missing-row "$i"
done
[[ $(grep -Ec '^src/StepGroupEnds3\.antt 3 [0-9]+ [0-9.]+$' errors) == 1 ]] || fail failed-row
[[ $(grep -c '^src/Step' result) == 3 && $(grep -c '^src/Step' errors) == 1 ]] || fail extra-row
rejected change-grouped/StepEnds.antt 6 --group-width 4

invalid() {
  rejected ok 0 "$@"
  [[ $status == 2 ]] && grep -Fq 'usage:' errors || fail "$@"
}

invalid --unknown 4GiB
invalid --prewarm
invalid --prewarm ''
invalid --prewarm crates
invalid --prewarm all --prewarm crate
invalid --planner grouped trailing
invalid --planner
invalid --planner both
invalid --planner whole --planner grouped
invalid --group-width
invalid --group-width 4 --group-width 4
invalid --group-width 1 --group-width 2
invalid --planner whole --group-width 8
invalid --group-width 1 --planner whole
for width in '' 0 3 5 16 01 -1 +2 ' 4' '8 ' 1.0; do
  invalid --group-width "$width"
done
invalid --process-memory
invalid --process-memory 4GiB --process-memory 4GiB
for cap in '' 0MiB 0GiB 01MiB -1GiB +1GiB 1.5GiB 1024 1KiB 4GB 4gib '4 GiB'; do
  invalid --process-memory "$cap"
done

# A failed import scan must stop before prewarming, even for a normal crate.
(
  grep() {
    if [[ ${!#} = src/Crate_lib1.antt ]]; then return 2; fi
    command grep "$@"
  }
  export -f grep
  rejected ok 0
)

# Only a joined crate imports its halves. Ignore unrelated retained files.
cat > "$original/src/Crate_lib1.antt" <<'ANTT'
from Build.LeftCrate_lib1 use value as LeftCrate_lib1
from Build.RightCrate_lib1 use value as RightCrate_lib1
value = join_table LeftCrate_lib1 RightCrate_lib1
ANTT
touch "$original"/src/{Left,Right}Crate_lib2.antt
echo left > "$original/src/LeftCrate_lib1.antt"
expected_parts="LeftCrate_lib1 RightCrate_lib1"
echo right > "$original/src/RightCrate_lib1.antt"
accepted both none 8 --prewarm crate
rm "$original/src/RightCrate_lib1.antt"
rejected ok 0
echo right > "$original/src/RightCrate_lib1.antt"
rm "$original/src/LeftCrate_lib1.antt"
rejected ok 0
echo left > "$original/src/LeftCrate_lib1.antt"
sed -i '/^from Build.Right/d' "$original/src/Crate_lib1.antt"
rejected ok 0

# Five-part finishes, halves and ordinary crates can share one project.
quarters=(HeaderCrate_lib1 FirstCrate_lib1 SecondCrate_lib1 ThirdCrate_lib1 FourthCrate_lib1)
for part in "${quarters[@]}"; do
  echo "$part" > "$original/src/$part.antt"
  echo "from Build.$part use value as $part"
done > quarter-imports
echo "value = join_parts ${quarters[*]}" > quarter-join
cat quarter-imports quarter-join > joined
crate=$original/src/Crate_lib1.antt
cp joined "$crate"
touch "$original"/src/{Header,First,Second,Third,Fourth}Crate_lib2.antt
for part in RightCrate_lib3 LeftCrate_lib3; do
  echo "$part" > "$original/src/$part.antt"
  echo "from Build.$part use value as $part"
done > "$original/src/Crate_lib3.antt"
echo 'value = join_table LeftCrate_lib3 RightCrate_lib3' >> "$original/src/Crate_lib3.antt"
expected_parts="${quarters[*]} LeftCrate_lib3 RightCrate_lib3"
accepted both 2176MiB 8 --prewarm crate --process-memory 2176MiB
accepted both none 8
for part in "${quarters[@]}"; do
  rm "$original/src/$part.antt"
  rejected ok 0
  echo "$part" > "$original/src/$part.antt"
  sed "/^from Build\\.$part /d" joined > "$crate"
  rejected ok 0
  cp joined "$crate"
done
: > "$original/src/HeaderCrate_lib1.antt"
rejected ok 0
echo HeaderCrate_lib1 > "$original/src/HeaderCrate_lib1.antt"
cat quarter-imports quarter-imports quarter-join > "$crate"
rejected ok 0
{ echo 'from Build.LeftCrate_lib1 use value as LeftCrate_lib1'; cat joined; } > "$crate"
rejected ok 0
sed 's/as FirstCrate_lib1/as FirstCrate_lib2/' joined > "$crate"
rejected ok 0
sed 's/FirstCrate_lib1 SecondCrate_lib1/SecondCrate_lib1 FirstCrate_lib1/' joined > "$crate"
rejected ok 0
cp quarter-join "$crate"
rejected ok 0
cp quarter-imports "$crate"
rejected ok 0
sed 's/join_parts/join_table/' joined > "$crate"
rejected ok 0

echo "Planner selection, process limits, cache isolation and failure handling passed."
