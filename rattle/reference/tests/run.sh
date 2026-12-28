#!/bin/bash
# Copyright 2026 Anthropic PBC
# SPDX-License-Identifier: Apache-2.0
# Modified by Rattle Community to propagate failed reads and retain requested test evidence.

# Checks each case against its "//=" lines. README.md says how to run this.

set -euo pipefail
: "${RUN_UNDER:?has to be a command that runs an unproved program}"
export LC_ALL=C ANTT=${ANTT:-antt} here
here=$(dirname "$(realpath "$0")")
# Keep temporary files and the cleanup path valid after changing directories.
if [[ -n ${TMPDIR:-} && $TMPDIR != /* ]]; then export TMPDIR=$PWD/$TMPDIR; fi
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

# compare CASE: prints a line unless the standard input is what the case expects, but for spaces.
compare() {
  local found expected
  found=$(cat)
  expected=$(sed -n 's|^//= ||p' "$1")
  [ "${found//[[:space:]]}" = "${expected//[[:space:]]}" ] || echo "${1#"$here"/}:" $found", not" $expected
}

for i in "${!programs[@]}"; do
  printf "\\x$(printf %02x "$i")" > input
  { status=0; timeout 60 $RUN_UNDER "$PWD/program" < input || status=$?; echo "returns $status"; } |
    compare "${programs[i]}"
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
