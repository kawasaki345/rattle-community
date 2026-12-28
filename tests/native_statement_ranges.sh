#!/bin/bash
# SPDX-License-Identifier: Apache-2.0
# Test statement boundaries, including the range example in sachinsharma3191's Rattle PR 312.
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

total=0 failed=0
check() {
  local name=$1 matcher=$2 input=$3 expected=${4:-first} first=7u8 fallback=false
  local call prefix ext file output status
  if [[ $expected == fallback ]]; then first=false; fallback=7u8; fi
  local rules="($matcher) => { $first };"
  if [[ $expected != "$no_rule" ]]; then rules+=" (\$(\$other:tt)*) => { $fallback };"; fi
  prefix="macro_rules! pick { $rules } fn probe() -> u8 { "
  call="pick!($input)"
  for ext in rs rt; do
    total=$((total + 1))
    file=$name.$ext
    output=$file.object
    echo "$prefix$call }" > "$file"
    status=0
    "$rattle" "${args[@]}" --output "$output" "$file" > stdout 2> stderr || status=$?
    if [[ $expected == first || $expected == fallback ]]; then
      if [[ $status == 0 && -s $output && -f $output && ! -L $output ]]; then continue; fi
    else
      printf 'error: %s\n --> %s:1:%d\n  |\n1 | %s\n  | %*s%s\n\nfound 1 error\n' \
        "$expected" "$file" "$((${#prefix} + 1))" "$(<"$file")" "${#prefix}" '' "${call//?/^}" > expected
      if [[ $status == 1 && ! -e $output && ! -L $output ]] && cmp -s expected stderr; then continue; fi
    fi
    echo "Unexpected result for $file (exit $status)" >&2
    cat stderr >&2
    failed=$((failed + 1))
  done
}

no_rule='no rule of the macro matches these arguments'
unsupported="a macro can't handle these tokens yet"
stmt='$s:stmt'

# Only the intended arm has type u8. The captured statement is never evaluated.
check leading "$stmt" 'let ..=1 = 2'
check path_bound "$stmt" 'let ..=u8::MAX = 7u8'
check spaced "$stmt" 'let ..= /* limit */ 4 = 2'
check typed "$stmt" 'let ..=1: u8 = 2'
check negative "$stmt" 'let ..=-1 = 2'
check bare "$stmt" 'let ..=1'
check otherwise "$stmt" 'let ..=1 = 2 else { return }'
check separator '$s:stmt;' 'let ..=1 = 2;'
check trailing "$stmt" 'let ..=1 = 2;' fallback
check repeated '$($s:stmt),+' 'let a = 0, let ..=1 = 2, let b = 3'

# Incomplete ranges and initializers must not silently take the token-tree arm.
check no_bound "$stmt" 'let ..=' "$unsupported"
check missing_before_eq "$stmt" 'let ..= = 2' "$unsupported"
check no_bound_before_comment "$stmt" 'let ..= /* limit */ = 2' "$unsupported"
check no_bound_before_colon "$stmt" 'let ..=: u8 = 2' "$unsupported"
check no_expr "$stmt" 'let ..=1 =' "$unsupported"
check regular "$stmt" 'let a: u8 = 2'
check bounded "$stmt" 'let 0..=1 = 2'
check extra "$stmt" 'let a = 2;' fallback
for kind in pat pat_param; do
  check "${kind}_bounded" "\$p:$kind" '0..=1'
  check "${kind}_leading" "\$p:$kind" '..=1' fallback
  check "${kind}_alone" "\$p:$kind" '..=1' "$no_rule"
done

if ((failed)); then
  echo "$failed of $total statement range cases failed." >&2
  exit 1
fi
echo "All $total statement range cases passed."
