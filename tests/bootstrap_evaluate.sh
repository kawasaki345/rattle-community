#!/bin/bash
# SPDX-License-Identifier: Apache-2.0
# Exercise the real evaluator and retry loop without building AnTT.
set -euo pipefail
root=$(realpath -e "${RATTLE_ROOT:-$(dirname "$0")/../rattle}")
work=$(mktemp -d --tmpdir="$(realpath -e "${TMPDIR:-/tmp}")")
trap 'rm -rf -- "$work"' EXIT
cd "$work"
unset TIME room
export ANTT=$work/antt JOBS=2 JOB_MEMORY=4 imports=$work/imports
source "$root/bootstrap/modules.sh"
touch imports
real_grep=$(command -v grep)
export real_grep

cat > antt <<'SH'
#!/bin/bash
set -eu
[[ $1 = nf && ${@: -2:1} = src/StepValue.antt && ${!#} = value ]]
echo "${room:-serial}" >> attempts
case $mode in
  empty) exit 0 ;;
  retry_empty) if [[ -n ${room:-} ]]; then exit 0; fi ;;
  retry_scan) if [[ -n ${room:-} ]]; then echo unscanned; exit 0; fi ;;
  refused) echo 'record {failures = ("bad" ∷ []); count = 0}'; exit 0 ;;
  record) echo 'record {failures = []; count = 0}'; exit 0 ;;
  partial) echo partial; echo 'checker failed' >&2; exit 17 ;;
esac
echo '[]'
SH

cat > grep <<'SH'
#!/bin/bash
set -eu
# A lookup can print a correct count and still fail to finish reading.
if [[ ${!#} == src/Lib.antt && $* == *'pub mod StepValue'* ]] &&
   [[ $mode == registry || ( $mode == retry_registry && -n ${room:-} ) ]]; then
  "$real_grep" "$@"
  echo registry >> faults
  exit 2
fi
if [[ $* == *'record {failures ='* ]] &&
   [[ $mode == scan || $mode == cached_scan || ( $mode == retry_scan && -n ${room:-} ) ]]; then
  echo scan >> faults
  exit 2
fi
exec "$real_grep" "$@"
SH
chmod +x antt grep
export PATH=$work:$PATH

compute() { echo '[]' | evaluate "$1" 'List ℕ'; }
export -f compute

failures=0
fail() {
  echo "$route/$mode: $1 (status $status)" >&2
  failures=$((failures + 1))
}

check() {
  local route=$1 mode=$2 status expected=serial
  export mode
  mkdir -p "$work/$route-$mode/src"
  cd "$work/$route-$mode"
  touch src/Lib.antt attempts faults
  case $mode in
    cached|cached_scan) echo '[]' > Value ;;
    cached_refused) echo 'record {failures = ("bad" ∷ []); count = 0}' > Value ;;
    zero) : > Value ;;
    registered|registry|retry_registry|duplicate)
      echo 'pub mod StepValue' > src/Lib.antt
      if [[ $mode == duplicate ]]; then echo 'pub mod StepValue' >> src/Lib.antt; fi
      cp src/Lib.antt registry.before ;;
  esac
  if [[ -f Value ]]; then cp Value original; fi
  # evaluate can exit its shell. Keep errexit active inside the driver.
  set +e
  (
    set -e
    if [[ $route == direct ]]; then compute Value; else echo Value | each compute; fi
  ) > stdout 2> stderr
  status=$?
  set -e

  if [[ $route == each ]]; then
    expected=4GiB
    case $mode in
      empty|scan|refused|partial|retry_*) expected+=$'\nserial' ;;
    esac
  fi
  if [[ -e registry.before ]]; then
    cmp -s registry.before src/Lib.antt || fail "changed existing registrations"
    case $mode in
      registry|duplicate) expected= ;;
      retry_registry) expected=serial ;;
    esac
  elif [[ $mode == list ]]; then
    echo 'pub mod StepValue' | cmp -s - src/Lib.antt || fail "expected one new registration"
  fi
  if [[ -e original ]]; then
    expected=
    cmp original Value || fail "changed a cached result"
  fi
  [[ $(< attempts) == "$expected" ]] || fail "unexpected checker calls"
  case $mode in
    registry|duplicate|empty|scan|refused|partial|zero|cached_scan|cached_refused)
      [[ $status != 0 ]] || fail "accepted a failed evaluation"
      if [[ ! -e original ]]; then
        [[ ! -e Value && ! -L Value ]] || fail "published a failed result"
      fi ;;
    *)
      [[ $status == 0 ]] || fail "rejected a valid evaluation"
      case $mode in
        record) echo 'record {failures = []; count = 0}' ;;
        *) echo '[]' ;;
      esac | cmp - Value || fail "wrong cached bytes" ;;
  esac
  case $mode in
    registry|retry_registry) [[ -s faults ]] || fail "registry fault did not run" ;;
    scan|retry_scan|cached_scan) [[ -s faults ]] || fail "scan fault did not run" ;;
    refused|cached_refused) "$real_grep" -Fq 'record {failures = ("bad" ∷ [])' stderr || fail "lost failure record" ;;
    partial) "$real_grep" -Fq 'checker failed' stderr || fail "lost checker error" ;;
  esac
}

for route in direct each; do
  for mode in list registered registry duplicate record cached zero cached_scan cached_refused empty scan refused partial; do
    check "$route" "$mode"
  done
done
check each retry_empty
check each retry_scan
check each retry_registry
((failures == 0)) || exit 1
echo "Evaluation, cache and retry checks passed."
