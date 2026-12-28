#!/bin/bash
# SPDX-License-Identifier: Apache-2.0
# Exercise macro selection in both dialects with matching bootstrap interfaces.
# Object compilation checks the selected arm's type without running a program.
set -euo pipefail
export LC_ALL=C
repo=$(realpath -e "$(dirname "$0")/..")
root=$(realpath -e "${RATTLE_ROOT:-$repo/rattle}")
rattle=$(realpath -e "${RATTLE:-$root/build/rattle}")
stage=$(realpath -e "${RATTLE_STAGE:-$root/build/stage5}")
work=$(mktemp -d --tmpdir="$(realpath -e "${TMPDIR:-/tmp}")")
trap 'rm -rf -- "$work"' EXIT
cd "$work"

args=(object --baseline --crate-name app)
for crate in core std; do
  args+=(--interface "$stage/$crate.interface" --codegen-interface "$stage/$crate.codegen-interface")
done

# Check the entire projection so paths, messages and excerpts cannot leak.
check_projection() {
  python3 -IB -X utf8 - "$repo" "$work/stderr" "$1" "$2" <<'PY'
import sys
from pathlib import Path

repo, report, category, column = sys.argv[1:]
sys.path.insert(0, repo)
from integration.adapters.compiler_diagnostics import normalize

expected = [{"version": "v1", "category": category, "line": 1, "column": int(column)}]
if normalize(Path(report).read_text(encoding="utf-8")) != expected:
    sys.exit("Unexpected v1 projection")
PY
}

total=0 failed=0
check() {
  local name=$1 source=$2 message=${3:-} span=${4:-} ext file output status before column
  local category=other
  case "$name" in
    typo|missing|separator|square|nested_missing|broken_rule|thin_arrow|later_arrow) category=parse ;;
  esac
  for ext in rs rt; do
    total=$((total + 1))
    file=$name.$ext
    output=$file.object
    printf '%s\n' "$source" > "$file"
    status=0
    "$rattle" "${args[@]}" --output "$output" "$file" > stdout 2> stderr || status=$?
    if [[ -z $message ]]; then
      if [[ $status == 0 && -f $output && -s $output && ! -L $output ]]; then continue; fi
    else
      before=${source%%"$span"*}
      column=$((${#before} + 1))
      printf 'error: %s\n --> %s:1:%d\n  |\n1 | %s\n  | %*s%s\n\nfound 1 error\n' \
        "$message" "$file" "$column" "$source" "${#before}" '' "${span//?/^}" > expected
      if [[ $status == 1 && ! -e $output && ! -L $output ]] && cmp -s expected stderr; then
        if ! check_projection "$category" "$column"; then
          echo "Expected $category at 1:$column for $file" >&2
          failed=$((failed + 1))
        fi
        continue
      fi
    fi
    echo "Unexpected result for $file (exit $status)" >&2
    cat stderr >&2
    failed=$((failed + 1))
  done
}

# Only the expected arm returns u8. The other arm would be a type error.
select_arm() {
  local name=$1 matcher=$2 input=$3 expected=$4 relay=${5:-}
  local first=7u8 fallback=false call=pick
  if [[ $expected == fallback ]]; then first=false; fallback=7u8; fi
  if [[ -n $relay ]]; then call=send; fi
  local rules="macro_rules! pick { ($matcher) => { $first }; (\$(\$other:tt)*) => { $fallback }; }"
  check "$name" "$rules $relay fn probe() -> u8 { $call!($input) }"
}

# Only the first token of an ungrouped expression is restricted.
legacy='$x:expr_2021'
select_arm ordinary "$legacy" '1 + 2' first
select_arm grouped_hole "$legacy" '(_)' first
select_arm grouped_const "$legacy" '(const { 1 })' first
select_arm nested "$legacy" 'f(_, const { 1 })' first
select_arm repeated '$($x:expr_2021),+' '1, (_), (const { 2 })' first
select_arm repeated_hole '$($x:expr_2021),+' '1, _' fallback
select_arm repeated_const '$($x:expr_2021),+' '1, const { 2 }' fallback
check transcribe 'macro_rules! pick { ($($x:expr_2021),+) => { ($($x),+).0 }; } fn probe() -> u8 { pick!(7u8, false) }'

# An expression forwarded to another macro is opaque. Forwarded token
# trees still expose the original underscore or const keyword.
expr='macro_rules! send { ($v:expr) => { pick!($v) }; }'
trees='macro_rules! send { ($($v:tt)*) => { pick!($($v)*) }; }'
for kind in hole const; do
  input=_
  if [[ $kind == const ]]; then input='const { 1 }'; fi
  select_arm "expr_$kind" '$x:expr' "$input" first
  select_arm "raw_$kind" "$legacy" "$input" fallback
  select_arm "forward_expr_$kind" "$legacy" "$input" first "$expr"
  select_arm "forward_tt_$kind" "$legacy" "$input" fallback "$trees"
  check "no_arm_$kind" "macro_rules! pick { ($legacy) => { 7u8 }; } fn probe() -> u8 { pick!($input) }" \
    'no rule of the macro matches these arguments' "pick!($input)"
done
check typo 'macro_rules! pick { ($x:expr_2022) => { 7u8 }; } fn probe() -> u8 { pick!(1) }' \
  'unknown macro fragment specifier after `:`' expr_2022
missing='expected a macro fragment specifier after `:`, such as `expr` or `ty`'
check missing 'macro_rules! pick { ($x:) => { 7u8 }; } fn probe() -> u8 { pick!(1) }' "$missing" ':'
check separator 'macro_rules! pick { ($x:, $y:expr) => { 7u8 }; } fn probe() -> u8 { pick!(1, 2) }' "$missing" ':'
check square 'macro_rules! pick { [$x:] => { 7u8 }; } fn probe() -> u8 { pick!(1) }' "$missing" ':'
check nested_missing 'macro_rules! pick { ($($($x:),+);+) => { 7u8 }; } fn probe() -> u8 { pick!(1) }' "$missing" ':'

# Only a single mistyped arrow between complete groups gets a precise span.
arrow='expected `=>` between a macro matcher and its body'
malformed='these rules are malformed, or have an unsupported fragment'
check broken_rule 'macro_rules! pick { ($x:expr) = { 7u8 }; } fn probe() -> u8 { pick!(1) }' "$arrow" '='
check thin_arrow 'macro_rules! pick { ($x:expr) -> { 7u8 }; } fn probe() -> u8 { pick!(1) }' "$arrow" '->'
check later_arrow 'macro_rules! pick { (a) => { 4u8 }; [b] -> (7u8) }' "$arrow" '->'
check no_body 'macro_rules! pick { () -> ; }' "$malformed" pick
check bad_separator 'macro_rules! pick { () = { 7u8 }, }' "$malformed" pick
check other_token 'macro_rules! pick { () : { 7u8 }; }' "$malformed" pick
check valid_rule 'macro_rules! pick { ($x:expr) => { 7u8 }; } fn probe() -> u8 { pick!(1) }'
check template_arrow 'macro_rules! pick { () => { fn probe() -> u8 { 7u8 } }; } pick!();'

if ((failed)); then
  echo "$failed of $total fragment cases failed." >&2
  exit 1
fi
echo "All $total macro fragment cases passed."
