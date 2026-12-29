#!/bin/bash
# SPDX-License-Identifier: Apache-2.0
# Exercise the MIR boundary reader and its consumers without building AnTT.
set -euo pipefail
unset RATTLE_BOOTSTRAP_MIR_GROUP RATTLE_BOOTSTRAP_MIR_RETRY RATTLE_BOOTSTRAP_SPLIT_NAMES
export LC_ALL=C
root=$(realpath "${RATTLE_ROOT:-$(dirname "$0")/../rattle}")
work=$(mktemp -d --tmpdir="$(realpath "${TMPDIR:-/tmp}")")
trap 'rm -rf -- "$work"' EXIT
cd "$work"
unset RATTLE_BOOTSTRAP_SPLIT_MIR TIME SKIPPED UNCOMPILED room JOB_MEMORY BATCH BATCH_BYTES
source "$root/reference/stage0/group-ends.sh"

# Run the actual driver up to assembly. Its evaluator caches results by
# start ID, so a spurious [0,0) would hide the real first translation.
mkdir -p reference/{mounts,stage0} bootstrap/mounts core
cp "$root"/reference/stage0/{stage0.sh,group-ends.sh} reference/stage0/
cp "$root"/bootstrap/{modules.sh,assembly-limits.sh} bootstrap/
touch reference/antt-project.json core/lib.rt
printf 'use Rattle.body.specs.Types\n' > reference/stage0/imports
ln -s /bin/true reference/mounts/generate.sh
ln -s /bin/true bootstrap/mounts/generate.sh
printf 'core core/lib.rt\n' > crates
printf '#!/bin/bash\nexit 42\n' > bootstrap/assemble.sh
cat > antt <<'SH'
#!/bin/bash
set -eu
if [[ $1 = check ]]; then exit 0; fi
[[ $1 = nf ]]
case ${*: -2:1} in
  src/StepSyntax*.antt)
    if [[ $MIR_TEST_MODE = parse ]]; then exit 17; fi
    echo '[]' ;;
  src/StepCrate_core.antt) echo 'record {failures = []; count = 0;}' ;;
  src/StepEnds.antt|src/StepGroupEnds0.antt)
    if [[ $MIR_TEST_MODE = many ]]; then
      printf '%s ∷ ' {1..101}
      echo '[]'
    else
      echo '(0 ∷ 1 ∷ 2 ∷ [])'
    fi ;;
  src/StepMir*.antt)
    step=${*: -2:1}
    echo "$step ${room:-serial}" >> translations
    if [[ $step = src/StepMir1.antt ]] &&
       [[ $MIR_TEST_MODE = fail || ( $MIR_TEST_MODE = retry && -n ${room:-} ) ]]; then
      echo partial
      exit 17
    fi
    if [[ $step = src/StepMir1.antt && $MIR_TEST_MODE = normal ]]; then
      printf 'record {id = 17;\n skipped = []} {s = 42}\n'
    else
      echo '[]'
    fi ;;
  src/StepMain.antt) echo 1 ;;
  *) echo '[]' ;;
esac
SH
chmod +x antt bootstrap/assemble.sh

run_driver() {
  status=0
  WORK=$work/run$split${1:+-$1} MIR_TEST_MODE=${1:-normal} ANTT=$work/antt \
    JOBS=${2:-1} SOURCE_BYTES=1 RATTLE_BOOTSTRAP_SPLIT_MIR=$split \
    bash reference/stage0/stage0.sh --unproved crates app || status=$?
}

failures=0
check_resume() {
  local run=run$split step=$src/StepMir1.antt index=$src/Lib.antt pass bad expected
  cp "$step" saved-step
  cp "$src/Mir1.antt" saved-module
  cp "$run/Mir1" saved-raw
  # step strips source annotations and define joins lines without a separator.
  [[ $(< saved-raw) = $'record {id = 17;\n skipped = []} {s = 42}' ]]
  printf '%s\n' 'use Rattle.body.specs.Types' 'abbrev pub value : Translated' \
    'value = record {id = 17; skipped = []}' | cmp - saved-module

  # An interrupted step may leave the raw evaluation without its module.
  rm "$src/Mir1.antt"
  run_driver
  [[ $status = 42 ]]
  cmp saved-module "$src/Mir1.antt"
  cmp saved-raw "$run/Mir1"
  [[ $(wc -l < "$run/translations") = 2 ]]

  # The module may have been published just before its registration was lost.
  [[ $(grep -Fxc 'pub mod Mir1' "$index") = 1 ]]
  cp "$index" saved-index
  sed -i '/^pub mod Mir1$/d; /^pub mod StepMir1$/d' "$index"
  for pass in recovery intact; do
    run_driver
    if [[ $status != 42 || $(grep -Fxc 'pub mod Mir1' "$index") != 1 ||
          $(grep -Fxc 'pub mod StepMir1' "$index") != 1 ||
          $(wc -l < "$run/translations") != 2 ]]; then
      echo "Expected one cached Mir1 registration without reevaluation (split=$split, $pass)" >&2
      ((failures += 1))
      break
    fi
    cmp saved-module "$src/Mir1.antt"
    cmp saved-raw "$run/Mir1"
    cmp saved-step "$step"
  done
  cp saved-index "$index"

  # Leave the first job uncached to detect dispatch before checking the second.
  cp "$run/Mir0" saved-first
  cp "$src/Mir0.antt" saved-first-module
  for bad in range crate missing-step deceptive orphan-module empty-raw empty-module \
      altered-module truncated-module altered-raw extra-module linked-module dangling-module duplicate-registration duplicate-step; do
    expected=Mir1
    : > "$run/translations"
    rm -f "$run/Mir0" "$src/Mir0.antt"
    cp saved-step "$step"
    cp saved-raw "$run/Mir1"
    cp saved-module "$src/Mir1.antt"
    rm -f "$src/Mir9.antt"
    case $bad in
      range) sed -i 's/Seen_core 1 2$/Seen_core 1 3/' "$step" ;;
      crate) sed -i 's/Seen_core/Seen_other/g' "$step" ;;
      missing-step) rm "$step" ;;
      deceptive) echo 'value = translate_batch Seen_core 1 3' >> "$step" ;;
      orphan-module) rm "$run/Mir1" ;;
      empty-raw) : > "$run/Mir1" ;;
      empty-module) : > "$src/Mir1.antt" ;;
      altered-module) sed -i 's/id = 17/id = 18/' "$src/Mir1.antt" ;;
      truncated-module) head -c -3 saved-module > "$src/Mir1.antt" ;;
      altered-raw) sed -i 's/id = 17/id = 18/' "$run/Mir1" ;;
      extra-module) cp saved-module "$src/Mir9.antt"; expected=Mir9 ;;
      linked-module) ln -sf "$PWD/saved-module" "$src/Mir1.antt" ;;
      dangling-module) ln -sf "$PWD/missing-module" "$src/Mir1.antt" ;;
      duplicate-registration) echo 'pub mod Mir1' >> "$index" ;;
      duplicate-step) cp saved-index "$index"; echo 'pub mod StepMir1' >> "$index"; expected=StepMir1 ;;
    esac
    run_driver 2> stale.log
    if [[ -L $src/Mir1.antt ]]; then unlink "$src/Mir1.antt"; fi
    if [[ $status != 1 || -e $run/Mir0 || -s $run/translations ]] || ! grep -Fq "cached $expected" stale.log; then
      echo "Expected cached $expected rejection before dispatch (split=$split, $bad), got $status" >&2
      ((failures += 1))
    fi
  done
  cp saved-index "$index"
  cp saved-first "$run/Mir0"
  cp saved-first-module "$src/Mir0.antt"
  cp saved-step "$step"
  cp saved-raw "$run/Mir1"
}

check_progress() {
  local mode=$1 run=run$split-$1 expected=$'1/2\n2/2'
  run_driver "$mode" 2 > progress.out 2> progress.err
  if [[ $mode = parse ]]; then
    [[ $status != 0 && $status != 42 && ! -e $run/translations ]]
    expect_progress ""
    return
  fi
  if [[ $mode = fail ]]; then
    [[ $status != 0 && $status != 42 && ! -e $run/Mir1 ]]
    expected=1/2
  else
    [[ $status = 42 ]] || { cat progress.err >&2; exit 1; }
  fi
  if [[ $mode = many ]]; then
    expected=$'1/101\n100/101\n101/101'
  else
    [[ $(grep -c '^src/StepMir0.antt ' "$run/translations") = 1 ]]
    [[ $(grep -c '^src/StepMir1.antt ' "$run/translations") = 2 ]]
    grep -Fxq 'src/StepMir1.antt 4GiB' "$run/translations"
    grep -Fxq 'src/StepMir1.antt serial' "$run/translations"
  fi
  if [[ $mode = retry ]]; then
    [[ $(< "$run/Mir1") = '[]' ]]
    expect_progress "$expected"
    # Both cached calls must count on the next run, without another evaluation.
    run_driver "$mode" 2 > progress.out 2> progress.err
    [[ $status = 42 && $(wc -l < "$run/translations") = 3 ]]
  fi
  expect_progress "$expected"
}

expect_progress() {
  local actual
  if grep -Fq 'MIR progress:' progress.out; then
    echo "Unexpected progress on stdout (split=$split)" >&2
    exit 1
  fi
  actual=$(sed -nE '/MIR progress:/ { s/^MIR progress: ([0-9]+\/[0-9]+) core [0-9]+s$/\1/; p; }' progress.err)
  if [[ $actual != "$1" ]]; then
    echo "Unexpected MIR progress (split=$split, $mode): $actual" >&2
    ((failures += 1))
  fi
}

for split in 0 1; do
  run_driver
  [[ $status = 42 ]] || { echo "Expected to reach assembly, got $status" >&2; exit 1; }
  src=run$split/src
  if [[ $split = 1 ]]; then test -s "$src/StepGroupEnds0.antt"; fi
  for start in 0 1; do
    actual=$(tail -n 1 "$src/StepMir$start.antt")
    [[ $actual = "value = translate_batch Seen_core $start $((start + 1))" ]] ||
      { echo "Unexpected translation (split=$split): $actual" >&2; exit 1; }
  done
  grep -Fq '(elim (id < 1) [ true ↦ Mir0 | false ↦ Mir1 ])' "$src/Whole.antt"
  [[ $(grep -c '^from Build.Mir' "$src/Whole.antt") = 2 ]]
  run_driver
  [[ $status = 42 ]]
  check_resume
  sed -i 's/Seen_core 0 1$/Seen_core 0 0/' "$src/StepMir0.antt"
  run_driver 2> stale.log
  [[ $status = 1 ]]
  grep -Fq 'cached Mir0 has a different range' stale.log
  check_progress parse
  check_progress retry
  check_progress fail
  check_progress many
done

# Reject a broken tail before attempting any append. A previously registered
# raw-only range need not have a module yet. Similar names must stay distinct.
mkdir src
for text in '' 'pub mod Mir1' $'pub mod  Mir1\n' $'mod Mir1\n' \
    $'pub mod Mir1\npub mod Mir1\n'; do
  printf '%s' "$text" > src/Lib.antt
  cp src/Lib.antt before
  if register_cached_mir Mir0 Mir1 2> registration.err; then
    echo 'Accepted a damaged registration index' >&2
    exit 1
  fi
  cmp before src/Lib.antt
done
printf 'pub mod %s\n' StepMir1 Mir10 Mir11 > src/Lib.antt
register_cached_mir Mir1 Mir10
printf 'pub mod %s\n' StepMir1 Mir10 Mir11 Mir1 | cmp - src/Lib.antt

expect_cuts() {
  printf '%s\n' "$1" > Ends
  read_batch_cuts
  [[ ${cuts[*]} = "$2" ]] || { echo "Unexpected cuts for $1: ${cuts[*]}" >&2; exit 1; }
}
expect_cuts '(0 ∷ 1 ∷ 2 ∷ [])' '0 1 2'
expect_cuts '(1 ∷ 2 ∷ [])' '0 1 2'
expect_cuts '(13 ∷ [])' '0 13'
expect_cuts '(0 ∷ 9 ∷ 10 ∷ 100 ∷ [])' '0 9 10 100'
expect_cuts '0 ∷ 1 ∷ 2 ∷ []' '0 1 2'
expect_cuts '78 ∷ 129 ∷ 175 ∷ []' '0 78 129 175'

for invalid in '' '[]' '(0 ∷ [])' '(0 ∷ 0 ∷ 2 ∷ [])' '(1 ∷ 1 ∷ 2 ∷ [])' '(2 ∷ 1 ∷ [])' \
    '2 ∷' '-1 ∷ []' '1 2 ∷ []' '10 ∷ 9 ∷ []' '2 ∷ [] 3' '01 ∷ []'; do
  printf '%s\n' "$invalid" > Ends
  if [[ -z $invalid ]]; then : > Ends; fi
  if read_batch_cuts; then
    echo "Accepted invalid Ends: $invalid" >&2
    exit 1
  fi
done
((failures == 0))
echo "MIR cuts, translations and lookup passed."
