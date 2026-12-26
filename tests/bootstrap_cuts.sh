#!/bin/bash
# SPDX-License-Identifier: Apache-2.0
# Exercise the MIR boundary reader and its consumers without building AnTT.
set -euo pipefail
export LC_ALL=C
root=$(realpath "${RATTLE_ROOT:-$(dirname "$0")/../rattle}")
work=$(mktemp -d --tmpdir="$(realpath "${TMPDIR:-/tmp}")")
trap 'rm -rf -- "$work"' EXIT
cd "$work"
unset RATTLE_BOOTSTRAP_SPLIT_MIR TIME SKIPPED UNCOMPILED
source "$root/reference/stage0/group-ends.sh"

# Run the actual driver up to assembly. Its evaluator caches results by
# start ID, so a spurious [0,0) would hide the real first translation.
mkdir -p reference/{mounts,stage0} bootstrap/mounts core
cp "$root"/reference/stage0/{stage0.sh,group-ends.sh} reference/stage0/
cp "$root/bootstrap/modules.sh" bootstrap/
touch reference/{antt-project.json,stage0/imports} core/lib.rt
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
  src/StepCrate_core.antt) echo 'record {failures = []; count = 0;}' ;;
  src/StepEnds.antt|src/StepGroupEnds0.antt) echo '(0 ∷ 1 ∷ 2 ∷ [])' ;;
  src/StepMain.antt) echo 1 ;;
  *) echo '[]' ;;
esac
SH
chmod +x antt bootstrap/assemble.sh

run_driver() {
  status=0
  WORK=$work/run$split ANTT=$work/antt JOBS=1 SOURCE_BYTES=1 RATTLE_BOOTSTRAP_SPLIT_MIR=$split \
    bash reference/stage0/stage0.sh --unproved crates app || status=$?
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
  sed -i 's/Seen_core 0 1$/Seen_core 0 0/' "$src/StepMir0.antt"
  run_driver 2> stale.log
  [[ $status = 1 ]]
  grep -Fq 'cached Mir0 has a different range' stale.log
done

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
echo "MIR cuts, translations and lookup passed."
