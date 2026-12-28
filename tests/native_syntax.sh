#!/bin/bash
# SPDX-License-Identifier: Apache-2.0
# Build the main parser's plain test harness with an existing Linux compiler.
# These baseline objects and the unproved link carry no compiler theorem.
set -euo pipefail
export LC_ALL=C
if [[ $# -gt 1 || ( ${1-all} != all && ${1-all} != short ) ]]; then
  echo "Usage: bash $0 [all|short]" >&2
  exit 2
fi
selection=${1-all}
repo=$(realpath -e -- "$(dirname -- "$0")/..")
root=$(realpath -e -- "${RATTLE_ROOT:-$repo/rattle}")
compiler=${RATTLE:-$root/build/rattle}
if [[ ! -f $compiler || ! -x $compiler ]]; then
  echo "Expected an executable Rattle compiler at $compiler" >&2
  exit 2
fi
compiler=$(realpath -e -- "$compiler")
tmp=$(realpath -e -- "${TMPDIR:-/tmp}")
work=$(mktemp -d --tmpdir="$tmp")
trap 'rm -rf -- "$work"' EXIT
export TMPDIR="$work"
ulimit -c 0
cd "$root"
source bootstrap/steps.sh
RATTLE_BOOTSTRAP_JOBS=1
prepare_jobs
compile "$compiler" "$work" compiler/syntax

# Only the tests crate needs --tests. Use its direct dependencies in BUILD order.
interfaces() {
  local label crate
  args=()
  for label; do
    crate=$(name "$label")
    args+=(--interface "$work/$crate.interface" --codegen-interface "$work/$crate.codegen-interface")
  done
}
children=$(dependencies compiler/syntax/tests)
interfaces $children
for kind in object interface codegen-interface test-list; do
  flags=(--tests)
  if [[ $kind = object ]]; then flags+=(--baseline); fi
  step "$compiler" "$work" syntax_tests "$kind" "${flags[@]}" "${args[@]}" compiler/syntax/tests/src/lib.rt
done
require_plain_files "$work/syntax_tests.test-list"
interfaces core syntax_tests std
harness=syntax_tests_run_harness
step "$compiler" "$work" "$harness" object --baseline "${args[@]}" bazel/harness/plain.rt
link "$compiler" "$work" "$harness"

# This suite has only ordinary, non-IO tests. The upstream runner
# must receive a nonempty selection with unambiguous ids and names.
cd "$work"
awk -v mode="$selection" '
  NF != 2 || length($1) != 16 || $1 !~ /^[a-f0-9]+$/ || $2 !~ /^syntax_tests::[^:]/ ||
    ids[$1]++ || names[$2]++ { print "Invalid or unexpected syntax test at line " NR > "/dev/stderr"; exit 1 }
  mode == "short" && $2 ~ /^syntax_tests::(deep::|long::|items::many_clauses_fit_on_a_line$)/ {
    print "excluded " $2 > "/dev/stderr"
    next
  }
  { print; selected++ }
  END {
    print mode " selection: " (selected + 0) " of " NR " tests" > "/dev/stderr"
    if (!selected) exit 1
  }' syntax_tests.test-list > selected
# No IO harness is expected. A missing id must fail even on the fallback.
bash "$root/bazel/run_tests.sh" "./$harness" /bin/false selected 600
