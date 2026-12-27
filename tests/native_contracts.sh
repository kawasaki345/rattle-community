#!/bin/bash
# SPDX-License-Identifier: Apache-2.0
# Compare trusted Rattle builds with matching compiler sources and distinct AnTT images.
set -euo pipefail
export LC_ALL=C
repo=$(realpath -e "$(dirname "$0")/..")
root=$(realpath -e "${RATTLE_ROOT:-$repo/rattle}")
prior=$(realpath -e "${RATTLE_PRIOR:?set RATTLE_PRIOR to the prior Rattle executable}")
current=$(realpath -e "${RATTLE:?set RATTLE to the revised Rattle executable}")
for tool in "$prior" "$current"; do
  [[ -f $tool && -x $tool ]] || { echo "Expected an executable." >&2; exit 1; }
done
if cmp -s "$prior" "$current"; then
  echo "Expected distinct builds." >&2
  exit 1
elif [[ $? != 1 ]]; then
  echo "Could not compare executables." >&2
  exit 1
fi

cd "$root"
work=$(mktemp -d --tmpdir="$(realpath -e "${TMPDIR:-/tmp}")")
trap 'rm -rf -- "$work"' EXIT
source "$repo/tests/native_logic.sh"
mkdir "$work/src"
src=$work/src/main.rt
printf 'fn main() -> u8 { 7 }\n' > "$src"
common=(--crate-name app --library-crates core --threads 1 "${logic[@]}")

control() {
  local tool=$1 prefix=$work/$2
  ANTT_CACHE_DIR="$prefix.write-cache" "$tool" contracts "${common[@]}" --output "$prefix.contracts" "$src"
  [[ -f $prefix.contracts && -s $prefix.contracts && ! -L $prefix.contracts ]]
  ANTT_CACHE_DIR="$prefix.read-cache" "$tool" theorem "${common[@]}" --contracts "$prefix.contracts" \
    --output "$prefix.theorem" "$src"
  [[ -f $prefix.theorem && -s $prefix.theorem && ! -L $prefix.theorem ]]
}
control "$prior" prior
control "$current" current

status=0
ANTT_CACHE_DIR="$work/cross-cache" "$current" theorem "${common[@]}" --contracts "$work/prior.contracts" \
  --output "$work/cross.theorem" "$src" 2> "$work/stderr" || status=$?
cat > "$work/expected" <<'EXPECTED'
error: in `Rattle.app.crate.closures`: module `Rattle.app.specs`: it is not at hand, and the part of it from a lower step of the build cannot be used: another build of antt wrote it. Run that step again with this build of antt

found 1 error
EXPECTED
if [[ $status != 1 || -e $work/cross.theorem || -L $work/cross.theorem ]] ||
   ! cmp -s "$work/expected" "$work/stderr"; then
  echo "Expected a refusal from the AnTT build check (exit $status)." >&2
  cat "$work/stderr" >&2
  exit 1
fi
echo "Both same-build controls passed and the revised reader refused the prior contracts."
