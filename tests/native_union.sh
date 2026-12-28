#!/bin/bash
# SPDX-License-Identifier: Apache-2.0
# Check the heading and span when a field called union lacks its colon.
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
  local name=$1 source=$2 heading=${3:-} before span after ext file output status
  if [[ -n $heading ]]; then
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
    if [[ -z $heading ]]; then
      if [[ $status == 0 && -s $output && -f $output && ! -L $output ]]; then continue; fi
    else
      printf 'error: %s\n --> %s:1:%d\n  |\n1 | %s\n  | %*s%s\n\nfound 1 error\n' \
        "$heading" "$file" "$((${#before} + 1))" "$source" "${#before}" '' "${span//?/^}" > expected
      if [[ $status == 1 && ! -e $output && ! -L $output ]] && cmp -s expected stderr; then continue; fi
    fi
    echo "Unexpected $mode result for $file (exit $status)" >&2
    cat stderr >&2
    failed=$((failed + 1))
  done
}

unsupported="unions aren't supported yet"
colon='expected `:`'
field=$colon
if [[ $mode == old ]]; then field=$unsupported; fi

check missing 'struct S { union @u8@ }' "$field"
check visible 'struct S { pub union @Word@ }' "$field"
check comment 'struct S { union/*gap*/@u16@ }' "$field"
check variant 'enum E { V { union @u32@ } }' "$field"
# Whitespace after a comma should not change the diagnostic.
check spaced 'struct S { a:u8, union @u8@ }' "$field"
check compact 'struct S { a:u8,union @u8@ }' "$colon"
check longer 'struct S { reunion @u8@ }' "$colon"
check ordinary 'struct S { other @u8@ }' "$colon"
check punctuation 'struct S { union @=@ 1 }' "$colon"
check valid 'pub struct S { pub union: u8 } pub fn read(s: &S) -> u8 { s.union }'

check item 'union @Bits@ { whole: u16 }' "$unsupported"
check public 'pub @union@ Bits { whole: u16 }' "$unsupported"
check local 'fn probe() { union @Bits@ { whole: u16 } }' "$unsupported"

if ((failed)); then
  echo "$failed of $total $mode union cases failed." >&2
  exit 1
fi
echo "All $total $mode union cases passed."
