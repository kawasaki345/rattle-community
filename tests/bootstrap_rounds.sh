#!/bin/bash
# SPDX-License-Identifier: Apache-2.0
# Stop before translation. No real checker is used.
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
if [[ $FAULT = starts && -e reached && ${!#} = *Crate_* ]]; then
  echo "${!#}" >> starts
  if [[ ${!#} = Crate_app ]]; then touch injected; exit 17; fi
fi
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
  exit "${1:-3}"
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
  if [[ $FAULT = join && $name = Crate_core ]]; then touch injected; refuse; fi
  if [[ ${FAULT#small-} = "check-$name" ]]; then touch injected; refuse; fi
  exit 0
fi
[[ $1 = nf ]]
name=${@: -2:1}
name=${name#src/Step}
name=${name%.antt}
if [[ $name = Syntax100_* ]]; then echo '[]'; exit 0; fi
echo "$name" >> calls.names
if [[ $name = Crate_app && $FAULT = small-* ]]; then
  touch injected
  echo partial
  if [[ $FAULT = small-other ]]; then exit 3; fi
  if [[ $FAULT = small-status ]]; then refuse 17; fi
  refuse
fi
if [[ $FAULT = "small-$name" ]]; then echo partial; refuse; fi
case $name in
  Part1_std) echo 'record {failures = []; unread = none}'; exit 0 ;;
  # A wrapper can consume standard input before invoking the checker.
  Round1_std) cat > /dev/null; more=true ;;
  Round1_app) more=true ;;
  Round2_app|Round2_std|Round1_other) more=false ;;
  Round*) exit 19 ;;
  Ends)
    touch reached
    if [[ $FAULT != starts ]]; then exit 17; fi
    echo '(0 ∷ 7 ∷ 12 ∷ 15 ∷ 20 ∷ [])'
    exit 0 ;;
  *_core) count=0 ;;
  *_std) count=7 ;;
  *_other) count=12 ;;
  Crate_app|Finish_app) count=15 ;;
  Brought_app) echo 'record {failures = []; count = 15; own = empty}'; exit 0 ;;
  *) exit 19 ;;
esac
case $FAULT:$name in
  small-count:Finish_app) count=16 ;;
  malformed:HeaderCrate_core) touch injected; count=00 ;;
  mismatch:FirstCrate_core|mismatch:RightFourthImported_core) touch injected; count=1 ;;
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
elif [[ ( $name = Imported_std && $FAULT = final ) || $FAULT = "failed-$name" ]]; then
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
  if [[ $expected = reject || $expected = invalid ]]; then echo keep > "$dir/antt-project.json"; fi
  env -i PATH="$work/bin:$PATH" LC_ALL=C ANTT="$work/antt" JOBS=1 WORK="$work/$dir" \
    room=3072MiB FAULT="$fault" RATTLE_BOOTSTRAP_SPLIT_NAMES="$mode" \
    timeout -k 2 15 bash reference/stage0/stage0.sh --unproved crates app > "$dir/log" 2>&1 || status=$?
  actual=$(paste -sd' ' "$dir/calls.names")
  if [[ $fault = small-link ]]; then [[ $status = 2 ]]; fi
  if [[ $expected = reject || $expected = invalid ]]; then
    [[ $status = 2 && -f app && $(<app) = keep && ! -e $dir/invoked &&
       $(<"$dir/antt-project.json") = keep ]]
    if [[ $expected = reject ]]; then grep -Fq 'fresh WORK' "$dir/log"
    else grep -Fq RATTLE_BOOTSTRAP_SPLIT_NAMES "$dir/log"; fi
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

# A small crate and the rendered joins and their check logs are legitimate.
# A whole raw result or a whole finish step alongside projections is not.
check_fixed_layout() {
  local dir=$1 mode=$2 entry path
  [[ -d $dir/split-names-$mode && -d $dir/src/.split-names-$mode ]]
  [[ -s $dir/Crate_app && -s $dir/src/StepCrate_app.antt ]]
  for entry in Imported_core Crate_core; do
    grep -q '^value = join_' "$dir/src/$entry.antt"
    [[ -f $dir/$entry.check.log ]]
  done
  for entry in Imported_core Crate_core src/StepCrate_std.antt; do
    path=$dir/$entry
    [[ ! -e $path && ! -L $path ]]
    if [[ $entry = src/* ]]; then cp "$dir/src/StepCrate_app.antt" "$path"
    else cp "$dir/HeaderImported_core" "$path"; fi
    drive "$dir" reject '' "$mode"
    [[ -s $path ]]
    rm "$path"
    ln -s missing "$path"
    drive "$dir" reject '' "$mode"
    [[ -L $path ]]
    rm "$path"
  done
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
check_fixed_layout fixed "$mode"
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

# Fixed quarters use five projections for both large results. The small
# crate still has a single raw result, and only later imports use rounds.
mode=fixed-quarters
marker=split-names-$mode
imports="${projections//_std/_core} check-Imported_core"
checked="$checks check-Imported_core"
group="$imports${imports//Imported/Crate}"
cached="$checked${checked//Imported/Crate}"
tail="Part1_std $two${group//_core/_std} $later${group//_core/_other} Crate_app Ends"
restart="${cached# } $two${cached//_core/_std} $later${cached//_core/_other} Ends"
drive full "${group# } $tail" '' "$mode"
src=full/src
[[ -d full/$marker && -d $src/.$marker && ! -e full/$marker/Crate_std ]]
[[ $(grep '^names: ' full/log | paste -sd' ') = 'names: core names: std names: other names: app' ]]
step "$src/StepHeaderImported_core.antt" 'named_header (import_crate *)' Syntax100_core
step "$src/StepFirstImported_std.antt" "first_part ($term)" "$deps"
for side in Header First Second Third Fourth; do
  projection=${side,,}_part
  if [[ $side = Header ]]; then projection=named_header; fi
  step "$src/Step${side}Crate_std.antt" "$projection (finish_crate * Imported_std)" 'Imported_std Crate_core'
done
for crate in core std other; do
  names="${parts//Imported_core/Crate_$crate}"
  step "$src/Crate_$crate.antt" 'join_parts *' "${names# }"
  grep -Fxq "value = join_parts$names" "$src/Crate_$crate.antt"
  [[ ! -e full/Crate_$crate && ! -e $src/StepCrate_$crate.antt ]]
done
cp "$src/Lib.antt" before
check_fixed_layout full "$mode"
drive full "$restart" '' "$mode"
cmp before "$src/Lib.antt"

# A rejected finish must stop before the next crate. Recheck all ten
# saved projections and both joins before doing any new normalization.
drive refused "${group# }" join "$mode"
[[ -s refused/Crate_core.check.log && ! -e refused/Part1_std ]]
drive refused "${cached# } $tail" '' "$mode"

# A damaged header, a disagreement and a failed normalization each stop
# before publication. On retry only successful parts may skip normalization.
drive halted "${imports# } HeaderCrate_core" malformed "$mode"
[[ ! -e halted/HeaderCrate_core ]]
drive halted "${checked# } HeaderCrate_core check-HeaderCrate_core FirstCrate_core" mismatch "$mode"
[[ ! -e halted/FirstCrate_core ]]
drive halted "${checked# } check-HeaderCrate_core FirstCrate_core check-FirstCrate_core SecondCrate_core" \
  limit-SecondCrate_core "$mode"
[[ ! -e halted/SecondCrate_core && ! -e halted/src/Crate_core.antt ]]
drive halted "${checked# } ${resume//Imported/Crate} check-Crate_core $tail" '' "$mode"

for other in fixed-rounds rounds4 auto 0; do drive full reject '' "$other"; done
for dir in fixed quarters old; do drive "$dir" reject '' "$mode"; done
for other in fixed-quarter fixed-quarters4 'fixed-quarters '; do drive invalid invalid '' "$other"; done
for orphan in HeaderCrate_core FourthCrate_std src/StepSecondCrate_core.antt; do
  mkdir -p orphan/src
  echo stale > "orphan/$orphan"
  drive orphan reject '' "$mode"
  [[ ! -e orphan/$marker && -s orphan/$orphan ]]
  rm "orphan/$orphan"
done
for wrong in LeftCrate_core RightCrate_std src/LeftCrate_core.antt src/StepLeftCrate_core.antt \
             src/StepRightImported_std.antt "$marker/Crate_core"; do
  touch "full/$wrong"
  drive full reject '' "$mode"
  rm "full/$wrong"
done
for wrong in HeaderCrate_std src/FourthCrate_core.antt; do
  touch "fixed/$wrong"
  drive fixed reject '' fixed-rounds
  rm "fixed/$wrong"
done
for witness in "full/$marker" "$src/.$marker"; do
  mv "$witness" parked
  drive full reject '' "$mode"
  mv parked "$witness"
done
# The planner must read the finish headers, not another projection with
# the same count. Stop at the last read, before the first translation.
drive full "$restart" starts "$mode"
[[ $(paste -sd' ' full/starts) = 'HeaderCrate_core HeaderCrate_std HeaderCrate_other Crate_app' ]]

# Fixed six splits only the last import projection. Its checked join is
# the fifth argument of join_parts. Finishes still use ordinary quarters.
mode=fixed-six
marker=split-names-$mode
left=LeftFourthImported_core
right=RightFourthImported_core
inner=FourthImported_core
prefix= seen=
for side in Header First Second Third; do
  prefix+=" ${side}Imported_core check-${side}Imported_core"
  seen+=" check-${side}Imported_core"
done
first_six="${prefix# } $left check-$left $right check-$right"
recheck="${seen# } check-$left check-$right"
joins="check-$inner check-Imported_core"
group="$first_six $joins${imports//Imported/Crate}"
cached="$recheck $joins${checked//Imported/Crate}"
tail="Part1_std $two ${group//_core/_std} $later ${group//_core/_other} Crate_app Ends"
restart="$cached $two ${cached//_core/_std} $later ${cached//_core/_other} Ends"
drive six "$group $tail" '' "$mode"
src=six/src
for side in Left Right; do
  projection=${side,,}_table
  step "$src/Step${side}FourthImported_core.antt" "$projection (fourth_part (import_crate *))" Syntax100_core
  step "$src/Step${side}FourthImported_std.antt" "$projection (fourth_part ($term))" "$deps"
done
for crate in core std other; do
  name=FourthImported_$crate
  [[ ! -e six/$name && ! -e $src/Step$name.antt && -f six/$name.check.log ]]
  step "$src/$name.antt" 'join_table *' "Left$name Right$name"
  grep -Fxq "value = join_table Left$name Right$name" "$src/$name.antt"
  names=${parts//_core/_$crate}
  step "$src/Imported_$crate.antt" 'join_parts *' "${names# }"
  grep -Fxq "value = join_parts$names" "$src/Imported_$crate.antt"
done
step "$src/StepFourthCrate_std.antt" 'fourth_part (finish_crate * Imported_std)' 'Imported_std Crate_core'
step "$src/Crate_std.antt" 'join_parts *' 'HeaderCrate_std FirstCrate_std SecondCrate_std ThirdCrate_std FourthCrate_std'
cp "$src/Lib.antt" before
check_fixed_layout six "$mode"
# An interrupted define can leave an incomplete module beside the raw files.
printf 'partial' > "six/$inner.new"
drive six "$restart" starts "$mode"
[[ ! -e six/$inner.new ]]
grep -Fxq "value = join_table $left $right" "$src/$inner.antt"
[[ $(paste -sd' ' six/starts) = 'HeaderCrate_core HeaderCrate_std HeaderCrate_other Crate_app' ]]
cmp before "$src/Lib.antt"

# A failed check can leave its raw value. Recheck it before proceeding.
# A failed normalization or mismatched count cannot supply a raw value.
drive held "${prefix# } $left check-$left" "check-$left" "$mode"
[[ ! -e held/$right ]]
for fault in mismatch "limit-$right"; do
  drive held "${seen# } check-$left $right" "$fault" "$mode"
  [[ ! -e held/$right && ! -e held/src/$inner.antt ]]
done
drive held "${seen# } check-$left $right check-$right" "check-$right" "$mode"
[[ ! -e held/src/$inner.antt ]]
drive held "$recheck check-$inner" "check-$inner" "$mode"
[[ -s held/$inner.check.log && ! -e held/src/Imported_core.antt ]]
drive held "$recheck $joins" check-Imported_core "$mode"
[[ ! -e held/HeaderCrate_core ]]
drive held "$recheck $joins${imports//Imported/Crate} $tail" '' "$mode"

for other in 0 1 4 auto rounds rounds4 fixed-rounds fixed-quarters; do drive six reject '' "$other"; done
for dir in fixed full; do drive "$dir" reject '' "$mode"; done
for wrong in FourthImported_core FourthImported_core.new src/StepFourthImported_std.antt LeftFourthCrate_core src/StepRightFourthCrate_std.antt; do
  ln -s missing "six/$wrong"
  drive six reject '' "$mode"
  rm "six/$wrong"
done
for wrong in LeftFourthImported_core src/RightFourthImported_std.antt src/StepLeftFourthImported_std.antt; do
  touch "full/$wrong"
  drive full reject '' fixed-quarters
  rm "full/$wrong"
done
# A valid regular check log must not excuse a linked half or log.
for held in LeftFourthImported_core src/StepRightFourthImported_std.antt FourthImported_core.check.log; do
  mv "six/$held" parked
  ln -s "$(realpath parked)" "six/$held"
  drive six reject '' "$mode"
  rm "six/$held"
  mv parked "six/$held"
done
for witness in "six/$marker" "$src/.$marker"; do
  mv "$witness" parked
  drive six reject '' "$mode"
  mv parked "$witness"
done

# Fixed ten preserves the exact inputs of each fixed-six import. All ten
# projections must be checked before the first of the six joins.
mode=fixed-ten
marker=split-names-$mode
leaves=(Header HeadFirst TailFirst LeftSecond RightSecond HeadThird TailThird
        HeadLeftFourth TailLeftFourth RightFourth)
fresh= recheck=
for side in "${leaves[@]}"; do
  fresh+=" ${side}Imported_core check-${side}Imported_core"
  recheck+=" check-${side}Imported_core"
done
joins='check-FirstImported_core check-SecondImported_core check-ThirdImported_core'
joins+=' check-LeftFourthImported_core check-FourthImported_core check-Imported_core'
group="${fresh# } $joins${imports//Imported/Crate}"
cached="${recheck# } $joins${checked//Imported/Crate}"
tail="Part1_std $two ${group//_core/_std} $later ${group//_core/_other} Crate_app Ends"
restart="$cached $two ${cached//_core/_std} $later ${cached//_core/_other} Ends"
drive ten "$group $tail" '' "$mode"
src=ten/src
ten_join() {
  local name=$1 op=$2
  shift 2
  [[ ! -e ten/$name && ! -e $src/Step$name.antt && -f ten/$name.check.log ]]
  step "$src/$name.antt" "$op *" "$*"
  grep -Fxq "value = $op $*" "$src/$name.antt"
}
for crate in core std other; do
  name=Imported_$crate
  ref=six/src/StepFirst$name.antt
  input=$(sed -n 's/^value = first_part (\(.*\))$/\1/p' "$ref")
  dependencies=$(grep '^from Build\.' "$ref")
  [[ -n $input ]]
  expressions=("named_header ($input)" "first_head ($input)" "first_tail ($input)"
               "left_table (second_part ($input))" "right_table (second_part ($input))"
               "first_part (right_table ($input))" "second_part (right_table ($input))"
               "first_part (fourth_part ($input))" "second_part (fourth_part ($input))"
               "right_table (fourth_part ($input))")
  for i in "${!leaves[@]}"; do
    file=$src/Step${leaves[i]}$name.antt
    [[ $(sed -n 's/^value = //p' "$file") = "${expressions[i]}" ]]
    [[ $(grep '^from Build\.' "$file") = "$dependencies" ]]
  done
  ten_join First$name join_first {Head,Tail}First$name
  ten_join Second$name join_table {Left,Right}Second$name
  ten_join Third$name join_left {Head,Tail}Third$name
  ten_join LeftFourth$name join_left {Head,Tail}LeftFourth$name
  ten_join Fourth$name join_table {Left,Right}Fourth$name
  ten_join "$name" join_parts {Header,First,Second,Third,Fourth}$name
  for file in Step{Header,First,Second,Third,Fourth}Crate_$crate.antt Crate_$crate.antt; do
    cmp "six/src/$file" "$src/$file"
  done
done
cp "$src/Lib.antt" before
check_fixed_layout ten "$mode"
echo partial > ten/LeftFourthImported_core.new
drive ten "$restart" starts "$mode"
[[ ! -e ten/LeftFourthImported_core.new ]]
[[ $(paste -sd' ' ten/starts) = 'HeaderCrate_core HeaderCrate_std HeaderCrate_other Crate_app' ]]
cmp before "$src/Lib.antt"

# Retry only the failed normalization. A refusal checking a leaf or a join
# must not start later joins, a finish or the next crate.
last=RightFourthImported_core
initial=${fresh% check-*}
prefix=${recheck% check-*}
drive recover "${initial# }" "limit-$last" "$mode"
for fault in mismatch "failed-$last"; do
  [[ ! -e recover/$last && ! -e recover/src/FirstImported_core.antt ]]
  drive recover "${prefix# } $last" "$fault" "$mode"
done
[[ ! -e recover/$last ]]
drive recover "${prefix# } $last check-$last" "check-$last" "$mode"
[[ ! -e recover/src/FirstImported_core.antt ]]
drive recover "${recheck# } ${joins%% check-LeftFourth*}" check-ThirdImported_core "$mode"
[[ ! -e recover/src/LeftFourthImported_core.antt ]]
drive recover "${recheck# } $joins" check-Imported_core "$mode"
[[ ! -e recover/HeaderCrate_core ]]
drive recover "${recheck# } $joins${imports//Imported/Crate} $tail" '' "$mode"

for other in 0 1 4 auto rounds rounds4 fixed-rounds fixed-quarters fixed-six; do
  drive ten reject '' "$other"
done
for dir in fixed full six; do drive "$dir" reject '' "$mode"; done
for wrong in StepHeadFirstImported_core.new TailLeftFourthImported_core.out LeftFourthImported_core.new; do
  ln -s missing "ten/$wrong"
  drive ten reject '' "$mode"
  rm "ten/$wrong"
done
for witness in "ten/$marker" "$src/.$marker"; do
  mv "$witness" parked
  drive ten reject '' "$mode"
  mv parked "$witness"
done
for wrong in FirstImported_core SecondImported_std.out src/StepThirdImported_core.antt \
             LeftFourthImported_std src/StepFourthImported_other.antt HeadFirstCrate_core \
             src/StepTailLeftFourthCrate_std.antt "$marker/Imported_std"; do
  touch "ten/$wrong"
  drive ten reject '' "$mode"
  rm "ten/$wrong"
done
for held in HeadFirstImported_core src/TailThirdImported_std.antt src/StepLeftSecondImported_std.antt \
            LeftFourthImported_core.check.log; do
  mv "ten/$held" parked
  ln -s "$(realpath parked)" "ten/$held"
  drive ten reject '' "$mode"
  rm "ten/$held"
  mv parked "ten/$held"
done
for wrong in TailFirstImported_core src/StepRightSecondImported_std.antt src/HeadThirdImported_core.antt; do
  ln -s missing "six/$wrong"
  drive six reject '' fixed-six
  rm "six/$wrong"
done
mkdir lost
cp ten/TailLeftFourthImported_core lost/
for other in fixed-ten fixed-six 0; do drive lost reject '' "$other"; done

# Two small crates isolate the fixed-ten recovery without replaying the large joins.
echo '// core' > core/lib.rt
printf '%s\n' 'core core/lib.rt' 'app appsrc/lib.rt core' > crates
drive direct 'Crate_core Crate_app Ends' '' fixed-ten
drive small 'Crate_core' limit-Crate_core fixed-ten
drive small 'Crate_core Crate_app' small-status fixed-ten
# A stale diagnostic from exit 17 cannot turn a later silent exit 3 into a retry.
drive small Crate_app small-other fixed-ten
for mode in fixed-six rounds; do
  drive "small-$mode" 'Crate_core Crate_app' small-retry "$mode"
done

recovery='Crate_app Round1_app check-Round1_app Round2_app check-Round2_app'
recovery+=' Brought_app check-Brought_app Finish_app check-Crate_app'
for failure in Round2_app Brought_app check-Brought_app Finish_app check-Crate_app; do
  drive small "${recovery%% "$failure"*} $failure" "small-$failure" fixed-ten
  [[ ! -e small/Crate_app ]]
done
# A successful direct retry must replace the failed check's rendered value.
echo stale > small/src/Crate_app.antt
cat > bin/mv <<'SH'
#!/bin/bash
if [[ $FAULT = render && $1 = Crate_app.new ]]; then touch injected; exit 17; fi
exec /usr/bin/mv "$@"
SH
chmod +x bin/mv
drive small Crate_app render fixed-ten
[[ ! -e small/Crate_app && $(<small/src/Crate_app.antt) = stale ]]
drive small 'Crate_app Ends' '' fixed-ten
cmp direct/src/Crate_app.antt small/src/Crate_app.antt
[[ $(grep -Fxc 'pub mod Crate_app' small/src/Lib.antt) = 1 ]]
rm small/Crate_app
drive small "${recovery% check-*}" small-count fixed-ten
[[ ! -e small/Crate_app ]]
ln -sf missing small/Brought_app
drive small Crate_app small-link fixed-ten
[[ -L small/Brought_app && ! -e small/Crate_app && ! -e small/missing ]]
rm small/Brought_app
echo keep > sentinel
ln -sf ../sentinel small/rounds.imports
drive small Crate_app small-link fixed-ten
[[ -L small/rounds.imports && ! -e small/Crate_app && $(<sentinel) = keep ]]
rm small/rounds.imports
drive small "$recovery Ends" small-retry fixed-ten
cmp direct/Crate_app small/Crate_app
[[ ! -e small/Finish_app && ! -e small/Imported_app ]]
step small/src/StepBrought_app.antt 'import_from_rounds * ([]) (Round1_app ∷ Round2_app ∷ [])' \
  'Syntax100_app Round1_app Round2_app Crate_core'
step small/src/StepFinish_app.antt 'finish_crate * Brought_app' 'Brought_app Crate_core'
cp small/src/Lib.antt before
drive small Ends starts fixed-ten
[[ $(paste -sd' ' small/starts) = 'Crate_core Crate_app' ]]
cmp before small/src/Lib.antt
echo 'Stage 0 import round checks passed.'
