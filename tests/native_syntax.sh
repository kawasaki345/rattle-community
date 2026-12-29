#!/bin/bash
# SPDX-License-Identifier: Apache-2.0
# Build the parser or macro expander's plain test harness with an existing Linux compiler.
# These baseline objects and the unproved link carry no compiler theorem.
set -euo pipefail
export LC_ALL=C
usage() {
  echo "Usage: bash $0 [all|short|expansion]" >&2
  exit 2
}
(( $# <= 1 )) || usage
selection=${1-all}
case $selection in
  all|short) library=compiler/syntax; test_crate=syntax_tests ;;
  expansion) library=compiler/syntax/expand:expansion; test_crate=expansion_tests ;;
  *) usage ;;
esac
test_dir=${library%:*}/tests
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
compile "$compiler" "$work" "$library"

# Only the tests crate needs --tests. Use its direct dependencies in BUILD order.
interfaces() {
  local label crate
  args=()
  for label; do
    crate=$(name "$label")
    args+=(--interface "$work/$crate.interface" --codegen-interface "$work/$crate.codegen-interface")
  done
}
children=$(dependencies "$test_dir")
interfaces $children
for kind in object interface codegen-interface test-list; do
  flags=(--tests)
  if [[ $kind = object ]]; then flags+=(--baseline); fi
  step "$compiler" "$work" "$test_crate" "$kind" "${flags[@]}" "${args[@]}" "$test_dir/src/lib.rt"
done
require_plain_files "$work/$test_crate.test-list"
# awk would accept a truncated final line and supply the missing LF.
if ! tail -c 1 "$work/$test_crate.test-list" | grep -qx ''; then
  echo "Empty or unterminated test list" >&2
  exit 1
fi
interfaces core "$test_crate" std
harness=${test_crate}_run_harness
step "$compiler" "$work" "$harness" object --baseline "${args[@]}" bazel/harness/plain.rt
link "$compiler" "$work" "$harness"

# Both suites have only ordinary, non-IO tests. The upstream runner
# must receive a nonempty selection with unambiguous ids and names.
cd "$work"
awk -v mode="$selection" -v crate="$test_crate" '
  NF != 2 || $0 != ($1 " " $2) || length($1) != 16 || $1 !~ /^[a-f0-9]+$/ ||
    $2 !~ ("^" crate "(::[^:[:cntrl:][:space:]]+)+$") ||
    ids[$1]++ || names[$2]++ { print "Invalid or unexpected syntax test at line " NR > "/dev/stderr"; exit 1 }
  mode == "short" && $2 ~ /^syntax_tests::(deep::|long::|items::many_clauses_fit_on_a_line$)/ {
    print "excluded " $2 > "/dev/stderr"
    next
  }
  { print; selected++ }
  END {
    print mode " selection: " (selected + 0) " of " NR " tests" > "/dev/stderr"
    if (!selected) exit 1
  }' "$test_crate.test-list" > selected
# No IO harness is expected. A missing id must fail even on the fallback.
bash "$root/bazel/run_tests.sh" "./$harness" /bin/false selected 600
