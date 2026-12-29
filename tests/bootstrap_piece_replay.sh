#!/bin/bash
# SPDX-License-Identifier: Apache-2.0
# Compare serial groups with retained, trusted Stage 1 normal forms on Linux.
set -euo pipefail
shopt -s inherit_errexit
export LC_ALL=C
usage() {
  echo "usage: $0 (--first-group|--all|--group START) (2|4) [--process-memory NMiB|NGiB]" >&2
  exit 2
}
first=0
case ${1-} in
  --first-group|--all) mode=${1#--}; shift ;;
  --group) mode=group; first=${2-}; (( $# >= 2 )) || usage; shift 2 ;;
  *) usage ;;
esac
[[ ${1-} == 2 || ${1-} == 4 ]] || usage
width=$1
shift
allowance=4GiB
if (( $# )); then
  [[ $# == 2 && $1 == --process-memory && $2 =~ ^[1-9][0-9]{0,5}(MiB|GiB)$ ]] || usage
  allowance=$2
fi
here=$(realpath -e "$(dirname "$0")/../rattle/bootstrap")
export JOBS=1 JOB_MEMORY=4
unset room TIME BATCH BATCH_BYTES RATTLE_BOOTSTRAP_SURVEY_BATCH
RATTLE_BOOTSTRAP_PIECE_GROUP=$width
source "$here/assembly-limits.sh"
if [[ $first != 0 ]]; then
  check_assembly_limit START "$first"
  (( first % width == 0 )) || usage
fi
root=$(realpath -e "${RATTLE_ROOT:-$here/..}")
stage=$(realpath -e "$root/build/stage1")
original=$stage/bootstrap.work
export ANTT=$root/build/cargo/release/antt imports=$here/imports
source "$here/modules.sh"
source "$here/piece-groups.sh"

# Copy only project and cache. evaluate skips existing outputs.
parent=$(realpath -e "${TMPDIR:-/tmp}")
if [[ $parent/ == "$stage/"* ]]; then
  echo "error: choose a temporary directory outside Stage 1" >&2
  exit 2
fi
[[ -x $ANTT && -f $ANTT && -d $original && ! -L $original ]]
[[ -d $original/src && -d $stage/antt-cache && -f $original/antt-project.json ]]
[[ -f $original/Count && ! -L $original/Count ]]
if [[ $mode == group ]]; then
  # Reject an impossible selection before copying the cache. The checker
  # still recomputes Count and we compare its complete output below.
  IFS= read -r -n 20 saved < "$original/Count"
  check_assembly_limit Count "$saved"
  printf '%s\n' "$saved" | cmp - "$original/Count"
  (( first < saved )) || usage
fi
special=$(find "$original/src" "$original/antt-project.json" "$stage/antt-cache" \
  ! -type d ! -type f -print -quit)
[[ -z $special ]] || { echo "error: expected plain project and cache files" >&2; exit 2; }
work=$(mktemp -d --tmpdir="$parent")
trap 'rm -rf -- "$work"' EXIT
cp -a --reflink=auto -- "$original/src" "$original/antt-project.json" "$stage/antt-cache" "$work/"
cd "$work"
export ANTT_CACHE_DIR=$work/antt-cache
measure() {
  python3 -IB -X utf8 - "$@" <<'PY'
import resource
import subprocess
import sys
import time

module = next(arg for arg in sys.argv[2:] if arg.startswith("src/") and arg.endswith(".antt"))
start = time.monotonic()
result = subprocess.run([*sys.argv[1:], "-j", "1"], stdin=subprocess.DEVNULL)
row = (module, result.returncode, resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss,
       round(time.monotonic() - start, 3))
with open("measurements", "a", encoding="utf-8") as log:
    print(*row, sep="\t", file=log)
if result.returncode:
    print(*row, sep="\t", file=sys.stderr)
    sys.exit(1)
PY
}
TIME=measure
for name in Target Compiled; do
  measure "$ANTT" check --step-limit 400000000000 --memory-limit 256GiB \
    --process-memory "$allowance" "src/$name.antt" > "$name.log" 2>&1 || { cat "$name.log" >&2; exit 1; }
done
echo "piece_count Layout" | room="$allowance" evaluate Count ℕ Layout
count=$(cat Count)
check_assembly_limit Count "$count"
printf '%s\n' "$count" | cmp - Count
cmp Count "$original/Count"
limit=$count
if [[ $mode != all ]] && (( count - first > width )); then limit=$((first + width)); fi
piece_group_range "$first" "$limit" "$width" "$allowance"
for ((i=first; i<limit; i++)); do
  [[ -f $original/Piece$i && ! -L $original/Piece$i ]]
  cmp "Piece$i" "$original/Piece$i"
done
[[ $(wc -l < measurements) == $((4 + (limit - first - 1) / width)) ]]
printf 'module\tstatus\tmax_rss_kib\tseconds\n'
cat measurements
if [[ $mode == group ]]; then
  echo "MATCH group $first:$limit/$count"
else
  echo "MATCH $mode $limit/$count"
fi
