#!/bin/bash
# SPDX-License-Identifier: Apache-2.0
# Only the error heading can change. Both modes check the same tokens and spans.
set -euo pipefail
export LC_ALL=C
if [[ $# != 1 || ( $1 != old && $1 != new ) ]]; then
  echo "Usage: bash $0 old|new" >&2
  exit 2
fi
mode=$1
root=$(realpath -e "${RATTLE_ROOT:-$PWD/rattle}")
rattle=$(realpath -e "${RATTLE:-$root/build/rattle}")
stage=$(realpath -e "${RATTLE_STAGE:-$root/build/stage5}")
work=$(mktemp -d --tmpdir="$(realpath -e "${TMPDIR:-/tmp}")")
trap 'rm -rf -- "$work"' EXIT
cd "$work"

args=(object --baseline --crate-name app)
for crate in core std; do
  args+=(--interface "$stage/$crate.interface" --codegen-interface "$stage/$crate.codegen-interface")
done

total=0 failed=0
check() {
  local name=$1 source=$2 message=${3:-} before span after ext file output status
  if [[ $mode == new && $# == 4 ]]; then message=$4; fi
  if [[ -n $message ]]; then
    # Mark the exact offending token, even when adjacent tokens look alike.
    IFS=@ read -r before span after <<< "$source"
    [[ -n $span ]] || exit 2
    source=$before$span$after
  fi
  for ext in rt rs; do
    total=$((total + 1))
    file=$name.$ext
    output=$file.object
    printf '%s\n' "$source" > "$file"
    status=0
    "$rattle" "${args[@]}" --output "$output" "$file" > stdout 2> stderr || status=$?
    if [[ -z $message ]]; then
      if [[ $status == 0 && -f $output && ! -L $output && -s $output ]]; then continue; fi
    else
      printf 'error: %s\n --> %s:1:%d\n  |\n1 | %s\n  | %*s%s\n\nfound 1 error\n' \
        "$message" "$file" "$((${#before} + 1))" "$source" "${#before}" '' "${span//?/^}" > expected
      if [[ $status == 1 && ! -e $output && ! -L $output ]] && cmp -s expected stderr; then continue; fi
    fi
    echo "Unexpected $mode result for $file (exit $status)" >&2
    cat stderr >&2
    failed=$((failed + 1))
  done
}

raw="\`r#\` can't come before this word; it is for keywords such as \`type\`"
ellipsis="\`...\` isn't supported, in a variadic function or in a range"
semi='expected `;`'
expression='expected an expression'

check joined 'fn probe() { let _ = bar@#@word; }' "$raw" "$semi"
check separated 'fn probe() { let _ = bar @#@word; }' "$raw" "$semi"
check underscore 'fn probe() { let _ = _r@#@word; }' "$raw" "$semi"
check spaced 'fn probe() { let _ = r @#@word; }' "$raw" "$semi"
check comment 'fn probe() { let _ = r /*gap*/ @#@word; }' "$raw" "$semi"
check no_word 'fn probe() { let _ = r@#@; }' "$raw" "$semi"
check after_space 'fn probe() { let _ = r@#@ word; }' "$raw" "$semi"
check after_comment 'fn probe() { let _ = r@#@/*gap*/word; }' "$raw" "$semi"
check twice 'fn probe() { let _ = r@#@#word; }' "$raw" "$semi"
check lifetime "fn f<'r@#@word>() {}" "$raw" 'expected `>`'
check reference "fn f(x: &'r@#@word u8) {}" "$raw" 'expected a type'
check ordinary "fn f<'x@#@word>() {}" 'expected `>`'
check other 'fn probe() { let _ = word@#@name; }' "$semi"

for name in foo self crate 123 _ ghost ensures requires proof; do
  check "raw_$name" "fn probe() { let _ = r@#@$name; }" "$raw"
done
check raw_let 'fn probe() { let r@#@ghost = 1; }' "$raw"
check raw_spaced_contract 'fn probe() { let _ = r@#@ ghost; }' "$raw" "$semi"
check raw_gap_contract 'fn probe() { let _ = r @#@ghost; }' "$raw" "$semi"
check contract_gap 'fn probe() { let _ = r@#@/*gap*/ghost; }' "$raw" "$semi"
check contract_comment 'fn probe() { let _ = r /*gap*/@#@ghost; }' "$raw" "$semi"
check contract_tail 'fn probe() { let _ = bar@#@ghost; }' "$raw" "$semi"
check contract_lifetime "fn f<'r@#@ghost>() {}" "$raw" 'expected `>`'
check raw_type 'fn probe(r#type: u8) -> u8 { r#type }'
check reserved 'fn probe() { let _ = @yield@; }' "this keyword isn't supported yet"

check dot_space 'fn probe() { let _ = 1.. @.@x; }' "$ellipsis" "$expression"
check dot_comment 'fn probe() { let _ = 1../*gap*/@.@x; }' "$ellipsis" "$expression"
check closure 'fn probe() { let _c = || .. @.@clone(); }' "$ellipsis" "$expression"
check dots 'fn probe() { let _ = 1..@.@x; }' "$ellipsis"
check variadic 'fn f(..@.@x) {}' "$ellipsis"
check grouped 'fn probe() { let _ = (1..).start; }'

check generated 'macro_rules! show { () => { 1.. .x }; } fn probe() { let _ = @show!()@; }' \
  "this macro's arguments or its expansion have a syntax error"
check forwarded 'macro_rules! give { ($i:ident) => { $i }; } fn probe(r#type: u8) -> u8 { give!(r#type) }'

if ((failed)); then
  echo "$failed of $total $mode token boundary cases failed." >&2
  exit 1
fi
echo "All $total $mode token boundary cases passed."
