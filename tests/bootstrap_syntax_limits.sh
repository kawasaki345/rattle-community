#!/bin/bash
# SPDX-License-Identifier: Apache-2.0
# Check the direct Stage 0 driver's per-worker process limit without running AnTT.
set -euo pipefail
root=$(realpath "${RATTLE_ROOT:-$(dirname "$0")/../rattle}")
work=$(mktemp -d --tmpdir="$(realpath "${TMPDIR:-/tmp}")")
trap 'rm -rf -- "$work"' EXIT
cd "$work"
mkdir -p reference/{mounts,stage0} bootstrap/mounts core
cp "$root"/reference/stage0/{stage0.sh,group-ends.sh} reference/stage0/
cp "$root"/bootstrap/{modules.sh,assembly-limits.sh} bootstrap/
touch reference/antt-project.json reference/stage0/imports
ln -s /bin/true reference/mounts/generate.sh
ln -s /bin/true bootstrap/mounts/generate.sh
echo 'core core/lib.rt' > crates
echo '// core' > core/lib.rt

cat > antt <<'SH'
#!/bin/bash
set -eu
case $1:$* in
  check:*Theorem.antt) exit 0 ;;
  nf:*src/StepCrate_core.antt*) touch reached-names; exit 17 ;;
  nf:*src/StepSyntax100_core.antt*|check:*src/Syntax100_core.antt*) ;;
  *) exit 1 ;;
esac
kind=$1 limit=none
while (($#)); do
  if [[ $1 = --process-memory ]]; then
    [[ $limit = none ]]
    limit=$2
    shift
  fi
  shift
done
echo "$kind $limit" >> observed
if [[ $kind = nf ]]; then
  echo '[]'
elif [[ $RETRY = always || ( $RETRY = yes && -n ${room:-} ) ]]; then
  exit 3
fi
SH
chmod +x antt

failures=0
run_case() {
  local jobs=$1 memory=$2 retry=$3 run=$work/$1-$3 status=0 want=255
  local options=()
  if [[ $memory != unset ]]; then options+=("JOB_MEMORY=$memory"); fi
  shift 3
  env -i PATH="$PATH" ANTT="$work/antt" WORK="$run" JOBS="$jobs" RETRY="$retry" "${options[@]}" \
    timeout --preserve-status -k 2 10 bash reference/stage0/stage0.sh --unproved crates app 2> "$run.log" || status=$?
  printf '%s\n' "$@" > expected
  if [[ $retry == always ]]; then
    want=124  # xargs reports a child exiting 255
    [[ ! -e $run/reached-names ]]
  else
    [[ -e $run/reached-names ]]
  fi
  if [[ $status != "$want" || -e app ]] || ! diff -u expected "$run/observed"; then
    echo "Unexpected syntax calls with JOBS=$jobs JOB_MEMORY=$memory (status $status)" >&2
    cat "$run.log" >&2
    ((failures += 1))
  fi
}

run_case 1 7 no 'nf none' 'check none'
run_case 2 unset no 'nf 4GiB' 'check 4GiB'
# A refused check reuses the completed parse, first with twice the room and finally alone.
run_case 4 7 yes 'nf 7GiB' 'check 7GiB' 'check 14GiB' 'check none'
run_case 4 7 always 'nf 7GiB' 'check 7GiB' 'check 14GiB' 'check none'
((failures == 0))
echo 'Stage 0 syntax worker limits passed.'
