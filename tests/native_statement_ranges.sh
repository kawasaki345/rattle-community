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
  local call prefix ext file output status marks
  if [[ $expected == fallback ]]; then first=false; fallback=7u8; fi
  local rules="($matcher) => { $first };"
  if [[ $expected != "$no_rule" ]]; then rules+=" (\$(\$other:tt)*) => { $fallback };"; fi
  if [[ $expected == tokens_first ]]; then
    rules="(\$(\$other:tt)*) => { $first }; ($matcher) => { $fallback };"
    expected=first
  fi
  prefix="macro_rules! pick { $rules } "
  call="pick!($input)"
  if (( $# == 5 )); then
    prefix+="macro_rules! relay { $5 } "
    call="relay!($input)"
  fi
  # The renderer draws one caret per character. Drop UTF-8 continuation bytes in the C locale.
  marks=${call//[$'\x80'-$'\xbf']/}
  prefix+="fn probe() -> u8 { "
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
        "$expected" "$file" "$((${#prefix} + 1))" "$(<"$file")" "${#prefix}" '' "${marks//?/^}" > expected
      if [[ $status == 1 && ! -e $output && ! -L $output ]] && cmp -s expected stderr; then continue; fi
    fi
    echo "Unexpected result for $file (exit $status)" >&2
    cat stderr >&2
    failed=$((failed + 1))
  done
}

no_rule='no rule of the macro matches these arguments'
unsupported="a macro can't handle these tokens yet"
missing_bound='an inclusive range pattern needs an upper bound'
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
check no_bound "$stmt" 'let ..=' "$missing_bound"
check missing_before_eq "$stmt" 'let ..= = 2' "$missing_bound"
check no_bound_before_comment "$stmt" 'let ..= /* limit */ = 2' "$missing_bound"
check no_bound_before_colon "$stmt" 'let ..=: u8 = 2' "$missing_bound"
check no_expr "$stmt" 'let ..=1 =' "$unsupported"
check regular "$stmt" 'let a: u8 = 2'
check bounded "$stmt" 'let 0..=1 = 2'
check extra "$stmt" 'let a = 2;' fallback
# A lower bound cannot make an incomplete inclusive pattern valid.
check bounded_empty "$stmt" 'let 1..=' "$missing_bound"
check bounded_eq "$stmt" 'let 1..= = 2' "$missing_bound"
check bounded_comment "$stmt" 'let 1..= /* end */ = 2' "$missing_bound"
check bounded_typed "$stmt" 'let 0..=: u8 = 2' "$missing_bound"
check bounded_negative "$stmt" 'let -3..= = 0' "$missing_bound"
check bounded_word "$stmt" 'let MIN..= = 0' "$missing_bound"
check bounded_path "$stmt" 'let u8::MIN..= = 0' "$missing_bound"
check bounded_semi '$s:stmt;' 'let 1..=;' "$missing_bound"
check bounded_repeat '$($s:stmt),+' 'let a = 1, let 1..= = a' "$missing_bound"
check bounded_open "$stmt" 'let 1.. = 2'
check bounded_signed "$stmt" 'let -3..=-1 = 0'
check bounded_word_end "$stmt" 'let MIN..=MAX = 0'
check bounded_path_end "$stmt" 'let u8::MIN..=u8::MAX = 0'
check bounded_text "$stmt" 'let "..=" = x'
check bounded_token "$stmt" 'let m!(1..=) = x'
check bounded_note "$stmt" 'let n /* ..= */ = 1'
check bounded_else "$stmt" 'let 0..=9 = x else { return }'
check bounded_pair "$stmt" 'let (1..=3, _) = x'

check tight "$stmt" 'let 1..==2' "$missing_bound"
check binding_empty "$stmt" 'let n @ 1..= = 2' "$missing_bound"
check binding_range "$stmt" 'let n @ 1..=3 = 2'
check separate "$stmt" 'let 1.. /* gap */ = 2'
check upper_some "$stmt" 'let Some(1..=3) = x'
check upper_after "$stmt" 'let 1..=2;' fallback

for kind in pat pat_param; do
  check "${kind}_bounded" "\$p:$kind" '0..=1'
  check "${kind}_leading" "\$p:$kind" '..=1' fallback
  check "${kind}_alone" "\$p:$kind" '..=1' "$no_rule"
done

check tuple_empty "$stmt" 'let (1..=, _) = v' "$missing_bound"
check paren_empty "$stmt" 'let (1..=) = x' "$missing_bound"
check ref_empty "$stmt" 'let &1..= = x' "$missing_bound"
check ref_full "$stmt" 'let &(1..=2) = x'
check variant_empty "$stmt" 'let Some(1..=) = x' "$missing_bound"
check open_empty "$stmt" 'let Some(..=) = x' "$missing_bound"
check slice_empty "$stmt" 'let [1..=] = x' "$missing_bound"
check struct_empty "$stmt" 'let S { x: 1..= } = x' "$missing_bound"
check branch_empty "$stmt" 'let S { f: n @ (0 | 1..=), g: _, .. } = x' "$missing_bound"
check branch_full "$stmt" 'let S { f: n @ (0 | 1..=3), g: _, .. } = x'
check opaque_bad "$stmt" 'let Pair(m!(1..=), 0..=) = x' "$missing_bound"
check opaque_good "$stmt" 'let Pair(m!(1..=), 0..=9) = x'
check or_empty '$p:pat' '0 | 1..=' "$missing_bound"
check alternatives '$p:pat_param | $q:pat_param' '1..= | _' "$missing_bound"
for kind in pat pat_param; do
  check "${kind}_empty" "\$p:$kind" '1..=' "$missing_bound"
  check "${kind}_tuple" "\$p:$kind" '(1..=, _)' "$missing_bound"
  check "${kind}_slice" "\$p:$kind" '[..=, ..]' "$missing_bound"
  check "${kind}_full" "\$p:$kind" '[1..=3, ..]'
  check "${kind}_macro" "\$p:$kind" 'm!([..=, ..])'
done

# Forwarding a token tree reparses it as part of a statement. Forwarding a
# pattern validates the capture before the inner call sees a fragment.
tokens='($($t:tt)*) => { pick!(let $($t)* = 2) };'
bounds='($lo:expr $(, $hi:literal)?) => { pick!(let $lo..= $($hi)? = 2) };'
pattern='($p:pat) => { pick!(let $p = 2) };'
mixed='($p:pat, $($r:tt)*) => { pick!(let ($p, $($r)*) = x) };'
check tokens_missing "$stmt" '1..=' "$missing_bound" "$tokens"
check tokens_valid "$stmt" '1..=3' first "$tokens"
check bounds_missing "$stmt" 'i8::MIN' "$missing_bound" "$bounds"
check bounds_valid "$stmt" 'i8::MIN, -1' first "$bounds"
check pattern_missing "$stmt" '1..=' "$missing_bound" "$pattern"
check pattern_valid "$stmt" '1..=3' first "$pattern"
check mixed_missing "$stmt" 'm!(1..=), 3..=' "$missing_bound" "$mixed"
check mixed_valid "$stmt" 'm!(1..=), 3..=4' first "$mixed"
check forwarded_high "$stmt" 'u8::MAX' first '($e:expr) => { pick!(let 1..=$e = 2) };'
check forwarded_number "$stmt" '3' first '($e:expr) => { pick!(let 1..=$e = 2) };'

# Check the attribute retry, siblings and a token-tree arm that wins before a pattern.
check blank_bad "$stmt" 'let S { #[cfg(all())] x: 1..= } = x' "$missing_bound"
check blank_good "$stmt" 'let S { #[cfg(all())] x: 1..=3 } = x'
check after_range_bad "$stmt" 'let (0..=1, 2..=) = x' "$missing_bound"
check after_range_good "$stmt" 'let (0..=1, 2..=3) = x'
check buried_good "$stmt" 'let (m!{0..=}, [m![1..=], ..]) = v'
check buried_bad "$stmt" 'let (m!{0..=}, [1..=, ..]) = v' "$missing_bound"

# A discarded expression or block can still contain a parsed pattern.
check nested_match "$stmt" 'let k = match n { 1..= => 0, _ => 1 }' "$missing_bound"
check nested_match_good "$stmt" 'let k = match n { 1..=2 => 0, _ => 1 }'
check nested_expr '$e:expr' 'match n { 1..= => 0, _ => 1 }' "$missing_bound"
check nested_expr_good '$e:expr' 'match n { 1..=3 => 0, _ => 1 }'
check nested_block '$b:block' '{ let 1..= = n; }' "$missing_bound"
check nested_block_good '$b:block' '{ let 1..=2 = n; }'
check nested_if '$e:expr' 'if let 1..= = n { true } else { false }' "$missing_bound"
check nested_if_good '$e:expr' 'if let 1..=2 = n { true } else { false }'
check for_pattern '$e:expr' 'for 1..= in xs {}' "$missing_bound"
check for_pattern_good '$e:expr' 'for 1..=2 in xs {}'
check opaque '$e:expr' 'm!(match n { 1..= => 0, _ => 1 })'
check save_range '$e:expr' '1..'
check save_slice '$b:block' '{ let [a, ..] = x; }'
check skip_bad '$p:pat' 'Some(1..=)' tokens_first
check match_stmt "$stmt" 'match n { 1..= => 0, _ => 1 }' "$missing_bound"
check match_valid "$stmt" 'match n { 1..=3 => 0, _ => 1 }'
check else_pat "$stmt" 'let ok = n else { let 1..= = n; }' "$missing_bound"
check else_ok "$stmt" 'let ok = n else { let 1..=4 = n; }'
check closure_bad '$e:expr' '|(1..=, _)| 0' "$missing_bound"
check closure_ok '$e:expr' '|(1..=3, _)| 0'

# Nested macro inputs are token trees. Their contents must remain opaque.
check opaque_pat "$stmt" 'let k = match n { m!(1..=) => 0, _ => 1 }'
check opaque_let '$b:block' '{ let m!(1..=) = n; }'
check opaque_block '$b:block' '{ show!{ let 1..= = n; } }'
check opaque_for '$e:expr' 'for m![1..=] in xs {}'
check opaque_arm '$e:expr' 'match n { 1..=3 => m!(1..=), _ => 1 }'
check open_tail '$e:expr' 'match n { 1.. => 0, _ => 1 }'
check open_start '$e:expr' 'if let ..=3 = n { true } else { false }'
check signed_both '$e:expr' 'match n { -3..=-1 => 1, _ => 0 }'
check expr_closed '$e:expr' '1..=2'
check arm_fallback '$e:expr' 'match n { 1..=3 => 1 };' fallback

# Const arguments and bodies can introduce patterns in other fragments.
check item_bad '$i:item' 'fn f() { let 1..= = n; }' "$missing_bound"
check item_good '$i:item' 'fn f() { let 1..=3 = n; }'
check ty_bad '$t:ty' '[u8; { let 1..= = n; 0 }]' "$missing_bound"
check ty_good '$t:ty' '[u8; { let 1..=3 = n; 0 }]'
check path_bad '$p:path' 'A<{ let 1..= = n; 0 }>' "$missing_bound"
check path_good '$p:path' 'A<{ let 1..=3 = n; 0 }>'
check meta_bad '$m:meta' 'a = { let 1..= = n; 0 }' "$missing_bound"
check meta_good '$m:meta' 'a = { let 1..=3 = n; 0 }'

# Items and blocks can defer each other. Keep deferred children inside their
# original spans, including in the copy with attributes replaced by spaces.
check body_opaque '$i:item' 'fn f() { show!{ let 1..= = n; } }'
check body_macro_pat '$i:item' 'fn f() { let m!(1..=) = n; }'
check body_match '$i:item' 'fn f() { match x { 1..= => 0 } }' "$missing_bound"
check body_match_ok '$i:item' 'fn f() { match x { 1.. => 0 } }'
check body_method '$i:item' 'impl A { fn f() { let 1..= = x; } }' "$missing_bound"
check body_method_good '$i:item' 'impl A { fn f() { let 1..=3 = x; } }'
check body_trait '$i:item' 'trait A { fn f() { let 1..= = x; } }' "$missing_bound"
check body_trait_good '$i:item' 'trait A { fn f() { let 1..=2 = x; } }'
check body_sig '$i:item' 'trait A { fn f(); }'
check body_mod '$i:item' 'mod m { fn f() { let 1..= = x; } }' "$missing_bound"
check body_mod_good '$i:item' 'mod m { fn f() { let 1..=3 = x; } }'
check body_lit '$i:item' 'fn f() { let p = "1..="; }'
check body_nested '$i:item' 'fn f() { fn g() { let 1..= = x; } }' "$missing_bound"
check body_nested_good '$i:item' 'fn f() { fn g() { let 1..=3 = x; } }'
check body_forward '$i:item' 'fn f() { let 1..= = x; }' "$missing_bound" '($($t:tt)*) => { pick!($($t)*) };'
check body_const '$i:item' 'const C: usize = { let 1..= = x; 0 };' "$missing_bound"
check body_const_ok '$i:item' 'const C: usize = { let 1..=2 = x; 0 };'
check body_item_stmt "$stmt" 'fn f() { let 1..= = n; }' "$missing_bound"
check body_item_stmt_good "$stmt" 'fn f() { let 1..=3 = n; }'
check child_tail '$b:block, $($tail:tt)*' '{ fn f() { fn g() { let 1..=2 = n; } } }, let 1..= = n'
check child_tail_bad '$b:block, $($tail:tt)*' '{ fn f() { fn g() { let 1..= = n; } } }, x' "$missing_bound"
check sibling_bad '$i:item' 'fn f(){ fn g(){ let 1..= = x; } let _ = "1..="; fn h(){ let 2..=3 = x; } }' "$missing_bound"
check nested_tokens '$b:block' '{ fn f() { fn g() { let p!(1..=) = n; } sink!{ let 1..= = n; } } 0 }'
check macro_body '$i:item' 'fn f(){ macro_rules! m { (1..=) => { let 1..= = x; }; } let _ = "fn g(){ let 1..= = n; }"; }'
check macro_top '$i:item' 'show!{ fn f(){ let 1..= = n; } }'
check blank_nested '$i:item' 'fn f(){ fn g(){ let S { #[cfg(all())] x: 1..= } = v; } }' "$missing_bound"
check blank_nested_ok '$i:item' 'fn f(){ fn g(){ let S { #[cfg(all())] x: 1..=2 } = v; } }'
check child_forward_bound '$i:item' '3' first '($hi:expr) => { pick!(fn f(){ fn g(){ let 1..=$hi = x; } }) };'
check blank_offset 'go $i:item' 'go fn f(){ fn g(){ let S { #[cfg(all())] x: 1..= } = v; } }' "$missing_bound"
check blank_offset_ok 'go $i:item' 'go fn f(){ fn g(){ let S { #[cfg(all())] x: 1..=2 } = v; } }'

# The primary span stays on the source invocation, even through a relay.
nested='($($t:tt)*) => { pick!(fn f() { let Some($($t)*) = n; }) };'
check nested_relay '$i:item' '1..=' "$missing_bound" "$nested"
check nested_relay_good '$i:item' '1..=2' first "$nested"
check unicode_nested '$i:item' 'fn f() { let _ = "猫"; let Some(1..=) = n; }' "$missing_bound"
check unicode_opaque '$i:item' 'fn f() { let _ = "猫"; let Some(m!(1..=)) = n; }'
check unicode_no_expr "$stmt" 'let 1..=2 /* λ */ =' "$unsupported"
check leading_no_match '$p:pat' '..=' "$no_rule"

if ((failed)); then
  echo "$failed of $total statement range cases failed." >&2
  exit 1
fi
echo "All $total statement range cases passed."
