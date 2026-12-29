#!/bin/bash
# Copyright 2026 Anthropic PBC
# SPDX-License-Identifier: Apache-2.0
# Modified by Rattle Community to distinguish runner failures, propagate read errors, retain evidence and bound AnTT workers.

# Checks each case against its "//=" lines. README.md says how to run this.

set -euo pipefail
: "${RUN_UNDER:?has to be a command that runs an unproved program}"
export LC_ALL=C ANTT=${ANTT:-antt} here
if [[ $RUN_UNDER != *[![:space:]]* ]]; then
  echo 'error: RUN_UNDER must name a command' >&2
  exit 2
fi
here=$(dirname "$(realpath "$0")")
# Keep temporary files and the cleanup path valid after changing directories.
if [[ -n ${TMPDIR:-} && $TMPDIR != /* ]]; then export TMPDIR=$PWD/$TMPDIR; fi
if [[ -v RATTLE_REFERENCE_ANTT_MIB ]]; then
  worker=$(realpath -e "$here/../../bootstrap/antt-worker.sh")
  source "$worker"
  check_antt_mib RATTLE_REFERENCE_ANTT_MIB "$RATTLE_REFERENCE_ANTT_MIB"
  if [[ ! -x $worker || $worker -ef $ANTT ]]; then
    echo "error: expected an executable worker distinct from ANTT" >&2
    exit 2
  fi
  export RATTLE_REFERENCE_CHECKER=$ANTT
  export ANTT=$worker
fi
if [[ -v RATTLE_REFERENCE_WORK ]]; then
  scratch=$RATTLE_REFERENCE_WORK
  if [[ -z $scratch ]]; then
    echo 'error: RATTLE_REFERENCE_WORK must name a new directory' >&2
    exit 2
  fi
  if [[ $scratch != /* ]]; then scratch=$PWD/$scratch; fi
  mkdir -m 700 -- "$scratch"
else
  scratch=$(mktemp -d)
  trap 'rm -r -- "$scratch"' EXIT
fi
cd -P -- "$scratch"

# The programs are the modules of one crate, whose main reads which of them to run.
programs=("$here"/programs/*/*.rt)
mkdir cases
{
  for i in "${!programs[@]}"; do
    sed -E "s/^fn main/pub fn main/; s/\\bcrate::/&case$i::/g; s/pub\\(crate\\)/pub(in crate::case$i)/g" \
      "${programs[i]}" > "cases/case$i.rt"
    helpers=$(sed -En 's/^mod (\w+);.*/\1/p' "${programs[i]}")
    for helper in $helpers; do
      install -D -m 644 "$here/helpers/$helper.rt" "cases/case$i/$helper.rt"
    done
    echo "mod case$i;"
  done
  echo 'fn main() -> u8 { let mut it = [255u8]; let _ = std::io::read(0, &mut it); match it[0] {'
  for i in "${!programs[@]}"; do echo "$i => case$i::main(),"; done
  echo '_ => 255 } }'
} > cases/main.rt

earlier=
for crate in core os access heap global alloc std; do
  echo "$crate $here/../../library/$crate/src/lib.rt$earlier"
  earlier+=" $crate"
done > crates
echo "declared $here/helpers/declared/lib.rt std" >> crates
echo "cases cases/main.rt os std declared" >> crates
WORK=$PWD/work "$here/../stage0/stage0.sh" --unproved crates program
if [[ ! -f program || ! -x program ]]; then
  echo 'error: missing executable program' >&2
  exit 1
fi

# compare CASE: prints a line unless the standard input is what the case expects, but for spaces.
compare() {
  local found expected
  found=$(cat)
  expected=$(sed -n 's|^//= ||p' "$1")
  [ "${found//[[:space:]]}" = "${expected//[[:space:]]}" ] || echo "${1#"$here"/}:" $found", not" $expected
}

# A shell status of 142 can mean either a returned byte or SIGALRM.
# Observe the runner directly and reserve the comparison for normal exits.
run_program() {
  python3 -I -B -c '
import os
import signal
import subprocess
import sys
import time

def terminate(signum, frame):
    sys.exit("program observer interrupted")

signal.signal(signal.SIGTERM, terminate)
try:
    runner = subprocess.Popen(sys.argv[1:], start_new_session=True)
except OSError as error:
    sys.exit(f"runner failed to start: {error}")
try:
    status = runner.wait(timeout=60)
except subprocess.TimeoutExpired:
    sys.exit("program timed out")
finally:
    if runner.returncode is None:
        # Keep the leader unreaped until the group has received both signals.
        signal.signal(signal.SIGTERM, signal.SIG_IGN)
        try:
            os.killpg(runner.pid, signal.SIGTERM)
            time.sleep(0.5)
            os.killpg(runner.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        runner.wait()
if status < 0:
    sys.exit(f"runner terminated by signal {-status}")
print("returns", status)
' $RUN_UNDER "$PWD/program" < input || {
    local status=$?
    echo "${1#"$here"/}: program runner failed (status $status)" >&2
    return "$status"
  }
}

for i in "${!programs[@]}"; do
  printf "\\x$(printf %02x "$i")" > input
  run_program "${programs[i]}" | compare "${programs[i]}"
done > failures

# Stage 0 skips what it refuses, so a case could pass without the item that it is about.
# An empty selection is fine. A read failure leaves the cases unverified.
{ grep ' cases::' work/skipped || [[ $? == 1 ]]; } |
  { grep -v '::unused: ' || [[ $? == 1 ]]; } >> failures

# judge CASE: takes it through the checks that stage 0 skips too.
judge() {
  local name data status line
  name=Case$(md5sum <<< "$1" | cut -c -16)
  data=$(od -An -v -tu1 "$1" | xargs printf '%s, ')
  {
    cat "$here/Verdict.antt.in"
    echo "value = verdict [ $data]"
  } > "work/src/$name.antt"
  echo "pub mod $name" >> work/src/Lib.antt
  if "$ANTT" nf --step-limit 10000000000 --memory-limit 256GiB "work/src/$name.antt" value > "$name.out" 2> "$name.err"; then
    tr -d '"' < "$name.out" | compare "$1"
    rm "$name.out" "$name.err"
  else
    status=$?
    printf '%s: checker exited %d\n' "${1#"$here"/}" "$status" >&2
    while IFS= read -r line || [[ -n $line ]]; do
      printf '%s: %s\n' "${1#"$here"/}" "$line" >&2
    done < "$name.err"
    return "$status"
  fi
}
export -f compare judge

verdicts=("$here"/verdicts/*/*.rt)
# The first goes alone, so that the others find what they share in antt's cache.
judge "${verdicts[0]}" >> failures
printf '%s\n' "${verdicts[@]:1}" |
  xargs -P "${JOBS:-8}" -I {} bash -euo pipefail -c 'judge "$0"' {} >> failures

cat failures
echo "$(wc -l < failures) of $((${#programs[@]} + ${#verdicts[@]})) cases fail"
[ ! -s failures ]
