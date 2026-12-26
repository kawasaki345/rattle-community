#!/bin/bash
# Exercise both source dialects with a trusted compiler and matching bootstrap interfaces.
# This checks object compilation only. No proof verdict is requested.
set -euo pipefail
export LC_ALL=C
root=$(realpath -e "${RATTLE_ROOT:-$(dirname "$0")/../rattle}")
rattle=$(realpath -e "${RATTLE:-$root/build/rattle}")
stage=$(realpath -e "${RATTLE_STAGE:-$root/build/stage5}")
work=$(mktemp -d --tmpdir="$(realpath -e "${TMPDIR:-/tmp}")")
trap 'rm -rf -- "$work"' EXIT
cd "$work"

args=(object --baseline --crate-name app)
for crate in core std; do
  args+=(--interface "$stage/$crate.interface" --codegen-interface "$stage/$crate.codegen-interface")
done

message='error: every alternative has to bind the same names with the same `ref` and `mut` modifiers'
failed=0
check_pair() {
  local name=$1 verdict=$2 type=$3 left=$4 right=$5
  local order pattern rest head source before ext file output status
  for order in forward reverse; do
    pattern="$left | $right"
    if [[ $order == reverse ]]; then pattern="$right | $left"; fi
    rest=
    if [[ $name == nested ]]; then
      pattern="Some($pattern)"
      rest=', None => 0'
    fi
    head="fn probe(mut v: $type) -> u8 { match v { $pattern"
    source="$head => *x$rest } }"
    # The last x in the pattern is the binding in the second alternative.
    before=${head%x*}
    for ext in rs rt; do
      file="$name-$order.$ext"
      output="$file.object"
      printf '%s\n' "$source" > "$file"
      status=0
      "$rattle" "${args[@]}" --output "$output" "$file" > stdout 2> stderr || status=$?
      if [[ $verdict == accept ]]; then
        if [[ $status == 0 && -f $output && -s $output && ! -L $output ]]; then continue; fi
      else
        printf '%s\n --> %s:1:%d\n  |\n1 | %s\n  | %*s^\n\nfound 1 error\n' \
          "$message" "$file" "$((${#before} + 1))" "$source" "${#before}" '' > expected
        if [[ $status == 1 && ! -e $output && ! -L $output ]] && cmp -s expected stderr; then continue; fi
      fi
      echo "Unexpected result for $file (expected $verdict, exit $status)" >&2
      cat stderr >&2
      failed=$((failed + 1))
    done
  done
}

# Compare written modifiers even when the inferred reference types coincide.
check_pair shared reject '(bool,u8,&u8)' '(true,ref x,_)' '(false,_,x)'
check_pair inferred reject '&(bool,u8)' '&(true,ref x)' '(false,x)'
check_pair plain accept '(bool,&(u8,),&u8)' '(true,(x,),_)' '(false,_,x)'
check_pair explicit accept '&(bool,u8)' '&(true,ref x)' '&(false,ref x)'
# A written ref agrees even if only one side can keep a temporary.
check_pair lifetime accept '(bool,&u8,u8)' '(true,&ref x,_)' '(false,_,ref x)'
check_pair nested reject 'Option<(bool,u8,&u8)>' '(true,ref x,_)' '(false,_,x)'
check_pair inferred_mut reject '&mut (bool,u8)' '&mut (true,ref mut x)' '(false,x)'
check_pair unique reject '(bool,u8,&mut u8)' '(true,ref mut x,_)' '(false,_,x)'

if ((failed)); then
  echo "$failed of 32 binding cases failed." >&2
  exit 1
fi
echo "Or-pattern bindings passed with 12 accepted inputs and 20 located refusals."
