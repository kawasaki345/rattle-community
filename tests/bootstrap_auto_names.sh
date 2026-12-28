#!/bin/bash
# SPDX-License-Identifier: Apache-2.0
# Exercise selective stage 0 naming and retry decisions without building a compiler.
set -euo pipefail
export LC_ALL=C
root=$(realpath "${RATTLE_ROOT:-$(dirname "$0")/../rattle}")
work=$(mktemp -d --tmpdir="$(realpath "${TMPDIR:-/tmp}")")
trap 'rm -rf -- "$work"' EXIT
cd "$work"

mkdir -p reference/{mounts,stage0} bootstrap/mounts core std small bin
cp "$root"/reference/stage0/{stage0.sh,group-ends.sh,split-names.sh} reference/stage0/
cp "$root"/bootstrap/{modules.sh,assembly-limits.sh} bootstrap/
touch reference/antt-project.json reference/stage0/imports
ln -s /bin/true reference/mounts/generate.sh
ln -s /bin/true bootstrap/mounts/generate.sh
printf '%-400000s\n' '// core' > core/lib.rt
printf '%-400000s\n' '// std' > std/lib.rt
echo '// app' > small/lib.rt
printf '%s\n' 'core core/lib.rt' 'std std/lib.rt core' 'app small/lib.rt core std' > crates

cat > bin/mv <<'SH'
#!/bin/bash
if [[ $FAULT = interrupted && ${!#} = split-names-auto/Imported_core ]]; then
  touch interrupted
  exit 17
fi
exec /usr/bin/mv "$@"
SH
cat > bin/head <<'SH'
#!/bin/bash
if [[ $FAULT = read && ${!#} = Imported_core ]]; then
  /usr/bin/head "$@"
  touch injected
  exit 17
fi
exec /usr/bin/head "$@"
SH
cat > bin/grep <<'SH'
#!/bin/bash
if [[ $FAULT = registry && $* = *'pub mod Imported_core src/Lib.antt' ]]; then
  touch injected
  exit 2
fi
exec /usr/bin/grep "$@"
SH
cat > antt <<'SH'
#!/bin/bash
set -eu
touch invoked
refusal() {
  echo 'antt: out of room: this process holds 3073 MiB of memory, over its limit of 3072 MiB (--process-memory SIZE; ...)' >&2
  exit "$1"
}
if [[ $1 = check && ( ${!#} = */Theorem.antt || ${!#} = src/Syntax* ) ]]; then exit 0; fi
[[ " $* " = *' --process-memory 3072MiB '* ]]
if [[ $1 = check ]]; then
  [[ -s ${!#} ]]
  echo "${!#}" >> checks
  case $FAULT in
    interrupted) touch injected; refusal 3 ;;
    "whole-${!#}")
      if grep -Fq 'value = record {' "${!#}"; then touch injected; refusal 3; fi ;;
    "check-${!#}") touch injected; refusal 3 ;;
    "status-${!#}") touch injected; refusal 17 ;;
    "text-${!#}") touch injected; echo 'memory limit exceeded' >&2; exit 3 ;;
  esac
  exit 0
fi
[[ $1 = nf ]]
touch ran-nf
name=${@: -2:1}
name=${name#src/Step}
name=${name%.antt}
case $name in Syntax100_*) echo '[]'; exit 0 ;; esac
echo "$name" >> calls.names
case $name in
  *_core) count=0 ;;
  *_std) count=7 ;;
  Crate_app) count=12 ;;
  Ends) echo '7 ∷ 12 ∷ 14 ∷ []'; exit 0 ;;
  Mir0|Mir7|Mir12) echo '[]'; exit 0 ;;
  BuiltIn) touch reached; exit 17 ;;
  *) exit 19 ;;
esac
if [[ " $LIMIT " = *" $name "* ]]; then echo partial; refusal 3; fi
case $FAULT in
  "wrong-$name") touch injected; refusal 17 ;;
  "error-$name") touch injected; echo 'memory limit exceeded' >&2; exit 3 ;;
  "invalid-$name") touch injected; count=00 ;;
  "mismatch-$name") touch injected; count=9 ;;
  "failed-$name") touch injected; echo 'record {failures = 1 ∷ []; count = 0; own = empty}'; exit 0 ;;
esac
echo "record {failures = []; count = $count; own = λ x. empty; indexes = λ x. no_items}"
SH
chmod +x antt bin/mv bin/head bin/grep

drive() {
  local dir=$1 expected=$2 limit=${3:-} fault=${4:-} mode=${5:-auto} status=0 actual
  mkdir -p "$dir"
  : > "$dir/calls.names"
  : > "$dir/checks"
  rm -f "$dir"/{injected,reached,ran-nf,invoked}
  echo keep > app
  if [[ $expected = reject ]]; then echo keep > "$dir/antt-project.json"; fi
  env -i PATH="$work/bin:$PATH" LC_ALL=C ANTT="$work/antt" JOBS=1 WORK="$work/$dir" \
    room=3072MiB LIMIT="$limit" FAULT="$fault" RATTLE_BOOTSTRAP_SPLIT_NAMES="$mode" \
    timeout -k 2 15 bash reference/stage0/stage0.sh --unproved crates app > "$dir/log" 2>&1 || status=$?
  actual=$(paste -sd' ' "$dir/calls.names")
  if [[ $expected = reject ]]; then
    [[ $status = 2 && -f app && $(<app) = keep && ! -e $dir/invoked &&
       $(<"$dir/antt-project.json") = keep ]]
    grep -Fq 'fresh WORK' "$dir/log"
    return
  fi
  if [[ $status = 0 || ( $status -ge 124 && $status != 255 ) || $actual != "$expected" ||
        ( -n $fault && ! -e $dir/injected ) || ( $expected = *BuiltIn && ! -e $dir/reached ) ||
        ( -n $expected && -e app ) ]]; then
    echo "$dir $mode $fault: exit $status, calls $actual" >&2
    cat "$dir/log" >&2
    exit 1
  fi
}

checked() {
  local dir=$1 name
  shift
  for name; do grep -Fxq "src/$name.antt" "$dir/checks"; done
}

whole='Imported_core Crate_core Imported_std Crate_std'
tail='Crate_app Ends Mir0 Mir7 Mir12 BuiltIn'
parts='FirstImported_std SecondImported_std ThirdImported_std FourthImported_std'
marker=split-names-auto

check_order() {
  printf 'src/%s.antt\n' "$@" | diff -u - recovered/checks
}

# The full normalization succeeds. Only checking the rendered record runs out of room.
drive recovered "Imported_core LeftImported_core RightImported_core Crate_core Imported_std Crate_std $tail" \
  '' whole-src/Imported_core.antt
[[ -d recovered/$marker/Imported_core && ! -e recovered/Imported_core && -s recovered/Imported_std ]]
[[ -s recovered/$marker/Imported_core/whole ]]
grep -Fq 'antt: out of room: this process holds' recovered/$marker/Imported_core/check.log
check_order Imported_core LeftImported_core RightImported_core $whole
grep -Fxq 'value = join_table LeftImported_core RightImported_core' recovered/src/Imported_core.antt

# Before the decision rename a restart must normalize again, never use the retired value.
drive stopped Imported_core '' interrupted
[[ -f stopped/interrupted && ! -e stopped/Imported_core && ! -e stopped/$marker/Imported_core ]]
drive stopped "$whole $tail"
checked stopped $whole

# A previously completed full import can hit the same limit at a later check.
drive recovered "HeaderImported_std $parts BuiltIn" '' whole-src/Imported_std.antt
[[ -d recovered/$marker/Imported_std && ! -e recovered/Imported_std ]]
prior='LeftImported_core RightImported_core Imported_core Crate_core'
check_order $prior Imported_std HeaderImported_std $parts Imported_std Crate_std
grep -Fxq "value = join_parts HeaderImported_std $parts" recovered/src/Imported_std.antt
drive recovered BuiltIn
check_order $prior HeaderImported_std $parts Imported_std Crate_std
for name in Imported_core Imported_std; do
  [[ $(grep -Fxc "pub mod $name" recovered/src/Lib.antt) = 1 ]]
  [[ -s recovered/$marker/$name/whole ]]
  grep -Fq 'antt: out of room: this process holds' "recovered/$marker/$name/check.log"
done

# A malformed first half must not block a clean retry of the same split.
drive half 'Imported_core LeftImported_core' Imported_core invalid-LeftImported_core
[[ -d half/$marker/Imported_core && ! -e half/LeftImported_core && ! -e half/src/LeftImported_core.antt ]]
drive half "LeftImported_core RightImported_core Crate_core Imported_std Crate_std $tail"
checked half $whole LeftImported_core RightImported_core

# Keep the checked prefix. A count mismatch must leave the quarter unpublished.
drive quarter 'Imported_core Crate_core Imported_std HeaderImported_std FirstImported_std SecondImported_std' \
  Imported_std mismatch-SecondImported_std
[[ -s quarter/FirstImported_std && ! -e quarter/SecondImported_std &&
   ! -e quarter/src/SecondImported_std.antt && ! -e quarter/src/Imported_std.antt ]]
drive quarter "SecondImported_std ThirdImported_std FourthImported_std Crate_std $tail"
checked quarter $whole HeaderImported_std $parts

# Preserve a malformed retained input for inspection. Never silently recompute it.
echo malformed > half/LeftImported_core
cp half/LeftImported_core retained
drive half ''
[[ ! -e half/ran-nf && ! -s half/checks ]]
cmp retained half/LeftImported_core

drive full "$whole $tail"
[[ -d full/$marker ]]
checked full $whole

# A failed lookup while publishing a cached result must not append a duplicate.
cp full/src/Lib.antt registry.before
drive full '' '' registry
cmp registry.before full/src/Lib.antt
[[ ! -e full/ran-nf && ! -s full/checks ]]
grep -Fq 'src/Lib.antt' full/log
drive full BuiltIn
checked full $whole
cmp registry.before full/src/Lib.antt

# Only the failed side splits. The batch planner needs both whole and left counts.
drive mixed "Imported_core LeftImported_core RightImported_core Crate_core Imported_std Crate_std LeftCrate_std RightCrate_std $tail" \
  'Imported_core Crate_std'
[[ -d mixed/$marker/Imported_core && -d mixed/$marker/Crate_std ]]
[[ ! -e mixed/Imported_core && ! -e mixed/Crate_std && -s mixed/Crate_core && -s mixed/Imported_std ]]
checked mixed $whole LeftImported_core RightImported_core LeftCrate_std RightCrate_std
drive mixed BuiltIn
checked mixed $whole LeftImported_core RightImported_core LeftCrate_std RightCrate_std

# Interrupt a later import after the header. A retry must skip both full probes.
drive retry "Imported_core Crate_core LeftCrate_core RightCrate_core Imported_std HeaderImported_std FirstImported_std" \
  'Crate_core Imported_std' error-FirstImported_std
[[ -d retry/$marker/Crate_core && -d retry/$marker/Imported_std && -s retry/HeaderImported_std ]]
drive retry "$parts Crate_std $tail"
checked retry $whole LeftCrate_core RightCrate_core HeaderImported_std $parts
grep -Fxq "value = join_parts HeaderImported_std $parts" retry/src/Imported_std.antt

# Neither the diagnostic nor the status alone suffices for nf or check.
for fault in wrong-Imported_core invalid-Imported_core failed-Imported_core status-src/Imported_core.antt; do
  dir=${fault%%-*}
  drive "$dir" Imported_core '' "$fault"
  [[ ! -e $dir/$marker/Imported_core ]]
done
# A refusal string left by an earlier run cannot justify a different failure.
drive wrong Imported_core '' error-Imported_core
[[ ! -e wrong/$marker/Imported_core ]]
drive status '' '' text-src/Imported_core.antt
[[ ! -e status/$marker/Imported_core ]]
drive status "Crate_core Imported_std Crate_std $tail"
drive full '' '' read
drive full '' '' text-src/Imported_core.antt
# A refused projection or reconstruction is final.
drive mixed '' '' check-src/LeftImported_core.antt
drive mixed '' '' check-src/Imported_core.antt

# Never silently choose between conflicting raw results and split decisions.
cp full/Imported_core mixed/Imported_core
drive mixed ''
echo malformed > full/Imported_core
drive full ''
: > full/Imported_core
drive full ''

for mode in 0 1 4; do
  drive retry reject '' '' "$mode"
  if [[ $mode = 0 ]]; then first=Imported_core; else first=LeftImported_core; fi
  drive "old$mode" "$first" '' "error-$first" "$mode"
  drive "old$mode" reject
done

# A split finish alone must be distinguishable from a completed mode 0 run.
drive finish "$whole LeftCrate_std RightCrate_std $tail" Crate_std
mv "finish/$marker" finish/saved-marker
for mode in auto 0 1 4; do drive finish reject '' '' "$mode"; done
mv finish/saved-marker "finish/$marker"
rmdir "finish/$marker/Crate_std"
drive finish reject
# With both markers gone, the whole import still looks like mode 0.
# A split finish must prevent that replay, even with only its right step.
rmdir "finish/src/.$marker" "finish/$marker"
for mode in 0 auto rounds 1 4; do drive finish reject '' '' "$mode"; done
mv finish/src/StepLeftCrate_std.antt saved-left
drive finish reject '' '' 0

# Interrupt before a second crate can write a Round. The finish alone
# distinguishes a rounds run from an ordinary one.
drive early 'Imported_core Crate_core LeftCrate_core' Crate_core error-LeftCrate_core rounds
[[ -s early/src/StepLeftCrate_core.antt && ! -e early/LeftCrate_core ]]
mv early/split-names-rounds early/saved
drive early reject '' '' rounds
rmdir early/src/.split-names-rounds
drive early reject '' '' 0
drive early reject '' '' rounds

# An intact mode marker cannot replace the recorded split decision.
mv quarter/$marker/Imported_std quarter/saved
drive quarter reject
ln -s ../saved "quarter/$marker/Imported_std"
drive quarter reject
echo 'Stage 0 automatic naming checks passed.'
