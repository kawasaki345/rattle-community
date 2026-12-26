#!/bin/bash
# Reuse a trusted Bazel build and check tracked and untracked theorems with and without alloc.
set -euo pipefail
export LC_ALL=C
root=$(realpath -e "${RATTLE_ROOT:-$(dirname "$0")/../rattle}")
rattle=$(realpath -e "${RATTLE:-$root/build/rattle}")
cd "$root"
out=$(realpath -e bazel-bin)
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT

mkdir "$work/src"
cat > "$work/src/lib.rt" <<'RT'
#[total]
pub fn blank_bytes() -> Vec<u8> {
    Vec::new()
}
RT

# Preserve the library order from the three layers of Bazel's checked logic.
logic=(--logic-hashes "$out/bazel/logic.hashes" --checked-logic "$out/bazel/checked_logic")
sed -En '/name = "(compiler_logic|stated_logic|logic)"/,/^\)/ s|.*"//(.*)": "(.*)",|\1 \2|p' \
  bazel/BUILD.bazel > "$work/libraries"
while read -r folder library; do
  case $folder in
    antt:std) folder=antt/lib ;;
    antt:native) folder=antt/lib/native ;;
    antt:reals) folder=antt/lib/reals ;;
    antt:text) folder=antt/lib/native-text ;;
    antt:*) folder=antt/port/${folder#antt:} ;;
    logic/linux/table) folder=$out/../../../external/+call_table+call_table ;;
  esac
  logic+=(--logic "$library=$folder/src")
done < "$work/libraries"

common=(--crate-name blank --threads 1)
interfaces=()
complete=()
missing=()
for crate in core os global access heap alloc std; do
  stem=$out/library/$crate/$crate
  interfaces+=(--interface "$stem.rti" --codegen-interface "$stem.rtc")
  complete+=(--contracts "$stem.contracts")
  if [[ $crate != alloc ]]; then missing+=(--contracts "$stem.contracts"); fi
done

"$rattle" interface "${common[@]}" --output "$work/blank.rti" --codegen-output "$work/blank.rtc" \
  "${interfaces[@]}" "$work/src/lib.rt"
common+=("${logic[@]}")
"$rattle" contracts "${common[@]}" --output "$work/blank.contracts" \
  "${interfaces[@]}" "${complete[@]}" "$work/src/lib.rt"
for mode in tracked untracked; do
  flags=()
  if [[ $mode == untracked ]]; then flags+=(--untracked); fi
  prefix=$work/$mode
  "$rattle" theorem "${common[@]}" "${flags[@]}" --output "$prefix.theorem" \
    "${interfaces[@]}" "${complete[@]}" --contracts "$work/blank.contracts" "$work/src/lib.rt"

  # Give each invocation its own fresh output and adjacent typing cache.
  inputs=(--contracts "$work/blank.contracts" "$prefix.theorem")
  "$rattle" typing "${common[@]}" --output "$prefix.complete.typing" "${complete[@]}" "${inputs[@]}"
  test -s "$prefix.complete.typing"
  status=0
  "$rattle" typing "${common[@]}" --output "$prefix.missing.typing" \
    "${missing[@]}" "${inputs[@]}" 2> "$prefix.errors" || status=$?
  if [[ $status != 1 || -e $prefix.missing.typing ]] ||
     ! grep -Fq 'antt says:' "$prefix.errors" ||
     ! grep -Fq 'PartPasses' "$prefix.errors" ||
     grep -Eiq -- 'compiler bug|--max-type-depth|split (a large|the longest)|ran out of steps' "$prefix.errors"; then
    echo "Unexpected $mode result without alloc.contracts (exit $status)" >&2
    cat "$prefix.errors" >&2
    exit 1
  fi
  if [[ $mode == tracked ]]; then
    grep -Eq -- '--contracts.*`alloc`|`alloc`.*--contracts' "$prefix.errors"
  else
    grep -Eq -- '--contracts.*transitive dependencies' "$prefix.errors"
    if grep -Eq 'the theorem read an interface|--contracts.*`alloc`|`alloc`.*--contracts' "$prefix.errors"; then exit 1; fi
  fi
done

status=0
"$rattle" typing "${common[@]}" --output "$work/duplicate.typing" "${complete[@]}" \
  --contracts "$out/library/alloc/alloc.contracts" "$work/tracked.theorem" 2> "$work/duplicate.errors" || status=$?
[[ $status == 1 && ! -e $work/duplicate.typing ]]
grep -Fq 'there are two contracts files for `alloc`' "$work/duplicate.errors"
echo "Typing accepted complete inputs and diagnosed missing and duplicate contracts."
