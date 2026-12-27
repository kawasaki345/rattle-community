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

# Nine crates need two groups and one final concatenation.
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
if [[ $fault == "$call" ]]; then exit 3; fi
cache=$ANTT_CACHE_DIR/lib.oantt
if [[ $action == check ]]; then
  [[ ! -e $cache ]]
  cmp "$RATTLE_ROOT/build/stage1/bootstrap.work/src/Crate_lib1.antt" src/Crate_lib1.antt
  if [[ -s src/Crate_lib1.antt ]]; then
    for half in LeftCrate_lib1 RightCrate_lib1; do
      cmp "$RATTLE_ROOT/build/stage1/bootstrap.work/src/$half.antt" "src/$half.antt"
      [[ $(grep -Fxc "pub mod $half" src/Lib.antt) = 1 ]]
    done
  fi
  [[ ! -e src/LeftCrate_lib2.antt && ! -e src/RightCrate_lib2.antt ]]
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
if [[ $fault == "change-$call" ]]; then echo '(1 ∷ 3 ∷ [])'; else echo '(1 ∷ 2 ∷ [])'; fi
SH
chmod +x build/cargo/release/antt

run() {
  local problem=$1
  shift
  : > calls
  status=0
  fault=$problem bash "$tests/bootstrap_batches.sh" "$@" > result 2> errors || status=$?
}

fail() {
  echo "Replay check failed (status $status) $*" >&2
  cat calls result errors >&2
  exit 1
}

accepted() {
  local mode=$1 cap=$2
  shift 2
  run ok "$@"
  [[ $status == 0 ]] || fail "$@"
  echo "check project/Every.antt $cap" > expected
  if [[ $mode != grouped ]]; then echo "nf whole/StepEnds.antt $cap" >> expected; fi
  if [[ $mode != whole ]]; then
    printf "nf grouped/Step%s.antt $cap\n" GroupEnds0 GroupEnds1 Ends >> expected
  fi
  diff -u expected calls || fail "$@"
  if [[ $mode == both ]]; then
    grep -Fxq 'Both plans match the saved normal form.' result || fail "$@"
  else
    grep -Fxq "The $mode plan matches the saved normal form." result || fail "$@"
    if grep -Fq 'Both plans' result; then fail "$@"; fi
  fi
}

accepted grouped 4GiB --planner grouped --process-memory 4GiB
accepted whole 1024MiB --process-memory 1024MiB --planner whole
accepted both none
accepted both 1GiB --process-memory 1GiB
accepted whole none --planner whole
accepted grouped none --planner grouped

rejected() {
  local problem=$1 count=$2
  shift 2
  run "$problem" "$@"
  [[ $status != 0 && $(wc -l < calls) == "$count" ]] || fail "$problem" "$@"
  if grep -Fq 'saved normal form.' result; then fail "$problem" "$@"; fi
}

rejected project/Every.antt 1
rejected empty 1
rejected whole/StepEnds.antt 2
rejected grouped/StepGroupEnds1.antt 3 --planner grouped --process-memory 1GiB
rejected grouped/StepEnds.antt 4 --planner grouped
rejected change-whole/StepEnds.antt 2 --planner whole
rejected change-grouped/StepEnds.antt 5

invalid() {
  rejected ok 0 "$@"
  [[ $status == 2 ]] && grep -Fq 'usage:' errors || fail "$@"
}

invalid --unknown 4GiB
invalid --planner grouped trailing
invalid --planner
invalid --planner both
invalid --planner whole --planner grouped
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
echo right > "$original/src/RightCrate_lib1.antt"
accepted both none
rm "$original/src/RightCrate_lib1.antt"
rejected ok 0
echo right > "$original/src/RightCrate_lib1.antt"
rm "$original/src/LeftCrate_lib1.antt"
rejected ok 0
echo left > "$original/src/LeftCrate_lib1.antt"
sed -i '/^from Build.Right/d' "$original/src/Crate_lib1.antt"
rejected ok 0

echo "Planner selection, process limits, cache isolation and failure handling passed."
