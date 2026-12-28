#!/bin/bash
# SPDX-License-Identifier: Apache-2.0
# Stop after naming, at the first MIR planning request. No real checker is used.
set -euo pipefail
export LC_ALL=C
root=$(realpath "${RATTLE_ROOT:-$(dirname "$0")/../rattle}")
work=$(mktemp -d --tmpdir="$(realpath "${TMPDIR:-/tmp}")")
trap 'rm -rf -- "$work"' EXIT
cd "$work"
mkdir -p reference/{mounts,stage0} bootstrap/mounts core std other appsrc bin
cp "$root"/reference/stage0/{stage0.sh,group-ends.sh,split-names.sh,imports} reference/stage0/
cp "$root"/bootstrap/{modules.sh,assembly-limits.sh} bootstrap/
touch reference/antt-project.json
ln -s /bin/true reference/mounts/generate.sh
ln -s /bin/true bootstrap/mounts/generate.sh
printf '%-400000s\n' '// core' > core/lib.rt
printf '%-400000s\n' '// macro_rules!' > std/lib.rt
printf '%-400000s\n' '// other' > other/lib.rt
echo '// app' > appsrc/lib.rt
printf '%s\n' 'core core/lib.rt' 'std std/lib.rt core' 'other other/lib.rt core std' \
  'app appsrc/lib.rt core std other' > crates

cat > bin/head <<'SH'
#!/bin/bash
if [[ $FAULT = read && ${!#} = Round2_std ]]; then
  /usr/bin/head "$@"
  touch injected
  exit 17
fi
exec /usr/bin/head "$@"
SH
cat > antt <<'SH'
#!/bin/bash
set -eu
touch invoked
if [[ $1 = check && ( ${!#} = */Theorem.antt || ${!#} = src/Syntax* ) ]]; then exit 0; fi
[[ " $* " = *' --process-memory 3072MiB '* ]]
refuse() {
  echo 'antt: out of room: this process holds 3073 MiB of memory, over its limit of 3072 MiB (--process-memory SIZE; ...)' >&2
  exit 3
}
if [[ $1 = check ]]; then
  [[ -s ${!#} ]]
  name=${!#}
  name=${name#src/}
  name=${name%.antt}
  echo "check-$name" >> calls.names
  if [[ $FAULT = whole && $name = Imported_std ]] && grep -Fq 'value = record {' "${!#}"; then
    touch injected
    refuse
  fi
  if [[ $FAULT = check && $name = Round2_std ]]; then touch injected; refuse; fi
  exit 0
fi
[[ $1 = nf ]]
name=${@: -2:1}
name=${name#src/Step}
name=${name%.antt}
if [[ $name = Syntax100_* ]]; then echo '[]'; exit 0; fi
echo "$name" >> calls.names
case $name in
  Part1_std) echo 'record {failures = []; unread = none}'; exit 0 ;;
  # A wrapper can consume standard input before invoking the checker.
  Round1_std) cat > /dev/null; more=true ;;
  Round2_std|Round1_other) more=false ;;
  Round*) exit 19 ;;
  Ends) touch reached; exit 17 ;;
  *_core) count=0 ;;
  *_std) count=7 ;;
  *_other) count=12 ;;
  Crate_app) count=15 ;;
  *) exit 19 ;;
esac
if [[ $name = Round2_std && $FAULT = @(nf|failed|bad|empty) ]]; then
  touch injected
  case $FAULT in
    nf) echo 'record {failures = []; more = false; brought = []}'; refuse ;;
    failed) echo 'record {failures = 1 ∷ []; more = false; brought = []}'; exit 0 ;;
    bad) more=falseish ;;
    empty) exit 0 ;;
  esac
fi
if [[ $name = Round* ]]; then
  echo "record {failures = []; more = $more; brought = []}"
elif [[ $name = Imported_std && $FAULT = final ]]; then
  touch injected
  echo 'record {failures = 1 ∷ []; count = 7; own = empty}'
elif [[ $FAULT = "limit-$name" ]]; then
  touch injected
  echo partial
  refuse
else
  echo "record {failures = []; count = $count; own = λ x. empty; indexes = λ x. no_items}"
fi
SH
chmod +x antt bin/head

drive() {
  local dir=$1 expected=$2 fault=${3:-} mode=${4:-rounds} status=0 actual
  mkdir -p "$dir"
  : > "$dir/calls.names"
  rm -f "$dir"/{invoked,injected,reached}
  echo keep > app
  if [[ $expected = reject ]]; then echo keep > "$dir/antt-project.json"; fi
  env -i PATH="$work/bin:$PATH" LC_ALL=C ANTT="$work/antt" JOBS=1 WORK="$work/$dir" \
    room=3072MiB FAULT="$fault" RATTLE_BOOTSTRAP_SPLIT_NAMES="$mode" \
    timeout -k 2 15 bash reference/stage0/stage0.sh --unproved crates app > "$dir/log" 2>&1 || status=$?
  actual=$(paste -sd' ' "$dir/calls.names")
  if [[ $expected = reject ]]; then
    [[ $status = 2 && -f app && $(<app) = keep && ! -e $dir/invoked &&
       $(<"$dir/antt-project.json") = keep ]]
    grep -Fq 'fresh WORK' "$dir/log"
    return
  fi
  if [[ $status = 0 || ( $status -ge 124 && $status != 255 ) || $actual != "$expected" ||
        ( -n $fault && ! -e $dir/injected ) || ( $expected = *Ends && ! -e $dir/reached ) || -e app ]]; then
    echo "$dir $mode $fault: exit $status, calls $actual, expected $expected" >&2
    cat "$dir/log" >&2
    exit 1
  fi
}

# Check both the term and its explicit Build imports, including order and multiplicity.
step() {
  local file=$1 term=$2 deps=$3
  [[ $(sed -n 's/^value = //p' "$file") = "${term%%\**}"*"${term#*\*}" ]]
  [[ $(sed -n 's/^from Build\.\([^ ]*\) use value as \1$/\1/p' "$file" | paste -sd' ') = "$deps" ]]
}

core='Imported_core check-Imported_core Crate_core check-Crate_core'
first='Round1_std check-Round1_std Round2_std'
two="$first check-Round2_std"
later='Round1_other check-Round1_other'
finish="Crate_std check-Crate_std $later Imported_other check-Imported_other Crate_other check-Crate_other"
whole="$two Imported_std check-Imported_std $finish"
marker=split-names-rounds

# A refusal during a round, including its check, must not select Named projections.
drive retry "$core Part1_std $first" nf
for fault in failed empty bad read; do drive retry "check-Imported_core check-Crate_core $first" "$fault"; done
drive retry "check-Imported_core check-Crate_core $two" check
drive retry "check-Imported_core check-Crate_core $two Imported_std" final
[[ -d retry/$marker && -d retry/src/.$marker && ! -e retry/$marker/Imported_std ]]
drive retry "check-Imported_core check-Crate_core $whole Crate_app Ends"
src=retry/src
step "$src/StepImported_core.antt" 'import_crate *' Syntax100_core
step "$src/StepRound1_std.antt" 'import_round * (Part1_std ∷ []) ([])' 'Syntax100_std Part1_std Crate_core'
step "$src/StepRound2_std.antt" 'import_round * (Part1_std ∷ []) (Round1_std ∷ [])' \
  'Syntax100_std Part1_std Round1_std Crate_core'
term='import_from_rounds * (Part1_std ∷ []) (Round1_std ∷ Round2_std ∷ [])'
deps='Syntax100_std Part1_std Round1_std Round2_std Crate_core'
step "$src/StepImported_std.antt" "$term" "$deps"
step "$src/StepCrate_std.antt" 'finish_crate * Imported_std' 'Imported_std Crate_core'
step "$src/StepRound1_other.antt" 'import_round * ([]) ([])' 'Syntax100_other Crate_core Crate_std'
step "$src/StepImported_other.antt" 'import_from_rounds * ([]) (Round1_other ∷ [])' \
  'Syntax100_other Round1_other Crate_core Crate_std'

# A restart recalculates even a well-formed stale terminal round, without duplicate registrations.
cp "$src/Lib.antt" before
cp retry/Round2_std retry/Round1_std
cp "$src/Round2_std.antt" "$src/Round1_std.antt"
drive retry "check-Imported_core check-Crate_core $two check-Imported_std check-Crate_std $later check-Imported_other check-Crate_other Ends"
grep -Fq 'more = true' "$src/Round1_std.antt"
cmp before "$src/Lib.antt"

projections=
for side in Header First Second Third Fourth; do
  projections+=" ${side}Imported_std check-${side}Imported_std"
done
drive checked "$core Part1_std $two Imported_std check-Imported_std$projections check-Imported_std $finish Crate_app Ends" whole
[[ -s checked/$marker/Imported_std/whole && ! -e checked/Imported_std ]]
step "checked/src/StepFirstImported_std.antt" "first_part ($term)" "$deps"
drive checked "check-Imported_core check-Crate_core $two check-HeaderImported_std check-FirstImported_std check-SecondImported_std check-ThirdImported_std check-FourthImported_std check-Imported_std check-Crate_std $later check-Imported_other check-Crate_other Ends"
drive split "$core Part1_std $two Imported_std$projections check-Imported_std $finish Crate_app Ends" limit-Imported_std
[[ -d split/$marker/Imported_std && ! -e split/Imported_std ]]
for side in Header First Second Third Fourth; do
  projection=${side,,}_part
  if [[ $side = Header ]]; then projection=named_header; fi
  step "split/src/Step${side}Imported_std.antt" "$projection ($term)" "$deps"
done
drive split "check-Imported_core check-Crate_core $two check-HeaderImported_std check-FirstImported_std check-SecondImported_std check-ThirdImported_std check-FourthImported_std check-Imported_std check-Crate_std $later check-Imported_other check-Crate_other Ends"

for mode in 0 1 4 auto rounds4; do drive retry reject '' "$mode"; done
mv "retry/$marker" saved
drive retry reject
mv saved "retry/$marker"
rmdir "retry/src/.$marker"
drive retry reject
mv "retry/$marker" saved
drive retry reject '' 0
drive old "$core Part1_std Imported_std" final auto
drive old reject

# rounds4 splits the first import into quarters. Later imports still use rounds.
four=split-names-rounds4
suffix="Part1_std $whole Crate_app Ends"
halves='LeftImported_core check-LeftImported_core RightImported_core check-RightImported_core'
drive legacy "Imported_core $halves check-Imported_core Crate_core check-Crate_core $suffix" limit-Imported_core
drive legacy reject '' rounds4
drive quarters "Imported_core${projections//_std/_core} check-Imported_core Crate_core check-Crate_core $suffix" \
  limit-Imported_core rounds4
[[ -d quarters/$four/Imported_core && -d quarters/src/.$four && ! -e quarters/Imported_core ]]
src=quarters/src
parts= checks=
for side in Header First Second Third Fourth; do
  projection=${side,,}_part
  if [[ $side = Header ]]; then projection=named_header; fi
  step "$src/Step${side}Imported_core.antt" "$projection (import_crate *)" Syntax100_core
  parts+=" ${side}Imported_core"
  checks+=" check-${side}Imported_core"
done
step "$src/Imported_core.antt" 'join_parts *' "${parts# }"
grep -Fxq "value = join_parts$parts" "$src/Imported_core.antt"
step "$src/StepImported_std.antt" "$term" "$deps"
cp "$src/Lib.antt" before
restart="$two check-Imported_std check-Crate_std $later check-Imported_other check-Crate_other Ends"
drive quarters "${checks# } check-Imported_core check-Crate_core $restart" '' rounds4
cmp before "$src/Lib.antt"
for mode in 0 1 4 auto rounds; do drive quarters reject '' "$mode"; done

# Resume from the split decision alone. A failed part cannot become a cached result.
mkdir -p partial/$four/Imported_core partial/src/.$four
drive partial "HeaderImported_core check-HeaderImported_core FirstImported_core check-FirstImported_core SecondImported_core" \
  limit-SecondImported_core rounds4
[[ ! -e partial/SecondImported_core && ! -e partial/src/Imported_core.antt ]]
resume='check-HeaderImported_core check-FirstImported_core SecondImported_core check-SecondImported_core'
resume+=' ThirdImported_core check-ThirdImported_core FourthImported_core check-FourthImported_core'
drive partial "$resume check-Imported_core Crate_core ${halves//Imported/Crate} check-Crate_core $suffix" limit-Crate_core rounds4
step partial/src/StepLeftCrate_core.antt 'left_table (finish_crate * Imported_core)' Imported_core
step partial/src/StepRightCrate_core.antt 'right_table (finish_crate * Imported_core)' Imported_core
step partial/src/Crate_core.antt 'join_table *' 'LeftCrate_core RightCrate_core'
grep -Fxq 'value = join_table LeftCrate_core RightCrate_core' partial/src/Crate_core.antt

# Both decisions exist. Reject a conflicting projection even with intact mode markers.
for wrong in RightImported_core FourthCrate_core; do
  touch "partial/src/Step$wrong.antt"
  drive partial reject '' rounds4
  rm "partial/src/Step$wrong.antt"
done
drive partial "${checks# } check-Imported_core check-LeftCrate_core check-RightCrate_core check-Crate_core $restart" '' rounds4

# Fixed rounds start directly with projections, even on the first import.
mode=fixed-rounds
marker=split-names-$mode
group="${projections//_std/_core} check-Imported_core ${halves//Imported/Crate} check-Crate_core"
cached="$checks check-Imported_core check-LeftCrate_core check-RightCrate_core check-Crate_core"
tail="Part1_std $two${group//_core/_std} $later${group//_core/_other} Crate_app Ends"
drive fixed "${group# } $tail" '' "$mode"
src=fixed/src
[[ -d fixed/$marker && -d $src/.$marker && ! -e fixed/$marker/Imported_core && ! -e fixed/$marker/Crate_std ]]
[[ $(grep '^names: ' fixed/log | paste -sd' ') = 'names: core names: std names: other names: app' ]]
if grep -q '^splitting ' fixed/log; then exit 1; fi
step "$src/StepHeaderImported_core.antt" 'named_header (import_crate *)' Syntax100_core
step "$src/StepFourthImported_std.antt" "fourth_part ($term)" "$deps"
step "$src/StepLeftCrate_std.antt" 'left_table (finish_crate * Imported_std)' 'Imported_std Crate_core'
step "$src/StepFirstImported_other.antt" 'first_part (import_from_rounds * ([]) (Round1_other ∷ []))' \
  'Syntax100_other Round1_other Crate_core Crate_std'
cp "$src/Lib.antt" before
drive fixed "${cached# } $two${cached//_core/_std} $later${cached//_core/_other} Ends" '' "$mode"
cmp before "$src/Lib.antt"

drive stopped "HeaderImported_core check-HeaderImported_core FirstImported_core check-FirstImported_core SecondImported_core" \
  limit-SecondImported_core "$mode"
[[ ! -e stopped/SecondImported_core && ! -e stopped/src/Imported_core.antt ]]
mv "stopped/$marker" marker1
mv "stopped/src/.$marker" marker2
drive stopped reject '' "$mode"
mv marker1 "stopped/$marker"
mv marker2 "stopped/src/.$marker"
drive stopped "$resume check-Imported_core ${halves//Imported/Crate} check-Crate_core $tail" '' "$mode"

drive old reject '' "$mode"
drive quarters reject '' "$mode"
for other in auto rounds4; do drive fixed reject '' "$other"; done
mkdir -p unmarked/src
echo 'pub mod Syntax100_core' > unmarked/src/Lib.antt
drive unmarked reject '' "$mode"
# A lost src directory must not turn old projections into a fresh run.
for raw in HeaderImported_core FourthImported_std LeftCrate_core RightCrate_std Crate_app Imported_core \
           Round1_std GroupEnds0 Ends Mir0; do
  dir=orphan-$raw
  mkdir "$dir"
  echo 'record {failures = []; count = 0; own = λ x. empty; indexes = λ x. no_items}' > "$dir/$raw"
  drive "$dir" reject '' "$mode"
  [[ ! -e $dir/$marker && ! -e $dir/src && -s $dir/$raw ]]
done
mkdir dangling
ln -s missing dangling/FirstImported_core
drive dangling reject '' "$mode"
for wrong in "$src"/Step{Imported_std,LeftImported_std,HeaderCrate_core}.antt "fixed/$marker/Crate_std"; do
  touch "$wrong"
  drive fixed reject '' "$mode"
  rm "$wrong"
done
for witness in "fixed/$marker" "$src/.$marker"; do
  mv "$witness" parked
  drive fixed reject '' "$mode"
  mv parked "$witness"
done
echo 'Stage 0 import round checks passed.'
