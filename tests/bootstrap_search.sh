#!/bin/bash
# SPDX-License-Identifier: Apache-2.0
# Check the Stage 0 lookup expression and its publication without invoking AnTT.
set -euo pipefail
export LC_ALL=C
root=$(realpath "${RATTLE_ROOT:-$(dirname "$0")/../rattle}")
work=$(mktemp -d --tmpdir="$(realpath "${TMPDIR:-/tmp}")")
trap 'rm -rf -- "$work"' EXIT
cd "$work"
echo 17 > Main

cat > driver <<'SH'
cuts=("$@")
limits=limits
define() {
  echo "$*" > defined
  cat >> defined
}

# Write the complete nested leaf before failing, for both the original
# echo implementation and the streaming writer. Leave the import list alone.
echo() {
  builtin echo "$@"
  if [[ $FAIL = yes && $1 = Mir8 ]]; then touch injected; return 17; fi
}
printf() {
  builtin printf "$@"
  if [[ $FAIL = yes && $1 = 'Mir%s' && ${2-} = 8 ]]; then touch injected; return 17; fi
}
SH

# Keep the real shell options, search and caller in one fresh process.
awk '
  /^set -euo pipefail$/ { options++; print }
  /^shopt -s inherit_errexit$/ { inherit++; print }
  /^search\(\) \{$/ { functions++; body = 1 }
  body { print; if ($0 == "}") body = 0 }
  /^main=\$\(cat Main\)$/ { starts++; caller = 1 }
  caller { print; if (/^[ ]+define Whole Source /) caller = 0 }
  END { if (options != 1 || inherit != 1 || functions != 1 || starts != 1 || body || caller) exit 1 }
' "$root/reference/stage0/stage0.sh" >> driver
bash -n driver

check() {
  local imports=$1 tree=$2
  shift 2
  echo "Whole Source BuiltIn Definers $imports" > expected
  echo "program_of limits BuiltIn Definers 17 (λ id. $tree)" >> expected
  FAIL=no timeout 10 bash driver "$@"
  cmp expected defined
  rm defined
}

check 'Mir0' 'Mir0' 0 21
check 'Mir0 Mir12' '(elim (id < 12) [ true ↦ Mir0 | false ↦ Mir12 ])' 0 12 22
check 'Mir0 Mir3 Mir16' \
  '(elim (id < 3) [ true ↦ Mir0 | false ↦ (elim (id < 16) [ true ↦ Mir3 | false ↦ Mir16 ]) ])' \
  0 3 16 19

# Only indices are arithmetic. An endpoint may exceed the shell integer range.
cuts=(0 1 7 8 18446744073709551616 18446744073709551620)
check 'Mir0 Mir1 Mir7 Mir8 Mir18446744073709551616' \
  '(elim (id < 7) [ true ↦ (elim (id < 1) [ true ↦ Mir0 | false ↦ Mir1 ]) | false ↦ (elim (id < 8) [ true ↦ Mir7 | false ↦ (elim (id < 18446744073709551616) [ true ↦ Mir8 | false ↦ Mir18446744073709551616 ]) ]) ])' \
  "${cuts[@]}"

status=0
FAIL=yes timeout 10 bash driver "${cuts[@]}" || status=$?
[[ -e injected ]]
if [[ $status = 0 || $status -ge 124 || -e defined ]]; then
  echo "A failed leaf write must stop before define Whole (exit $status)" >&2
  exit 1
fi
echo 'Stage 0 lookup tree checks passed.'
