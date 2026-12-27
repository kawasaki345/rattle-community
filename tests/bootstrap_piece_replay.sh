#!/bin/bash
# SPDX-License-Identifier: Apache-2.0
# Compare serial groups with retained, trusted Stage 1 normal forms on Linux.
set -euo pipefail
shopt -s inherit_errexit
export LC_ALL=C
if [[ $# != 2 || ( $1 != --all && $1 != --first-group ) || ( $2 != 2 && $2 != 4 ) ]]; then
  echo "usage: $0 (--first-group|--all) (2|4)" >&2
  exit 2
fi
mode=${1#--}
width=$2
here=$(realpath -e "$(dirname "$0")/../rattle/bootstrap")
root=$(realpath -e "${RATTLE_ROOT:-$here/..}")
stage=$(realpath -e "$root/build/stage1")
original=$stage/bootstrap.work
export ANTT=$root/build/cargo/release/antt imports=$here/imports
export JOBS=1 JOB_MEMORY=4
unset room TIME BATCH BATCH_BYTES RATTLE_BOOTSTRAP_SURVEY_BATCH
RATTLE_BOOTSTRAP_PIECE_GROUP=$width
source "$here/assembly-limits.sh"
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
    --process-memory 4GiB "src/$name.antt" > "$name.log" 2>&1 || { cat "$name.log" >&2; exit 1; }
done
echo "piece_count Layout" | room=4GiB evaluate Count ℕ Layout
count=$(cat Count)
check_assembly_limit Count "$count"
printf '%s\n' "$count" | cmp - Count
[[ -f $original/Count && ! -L $original/Count ]]
cmp Count "$original/Count"
limit=$count
if [[ $mode == first-group && $limit -gt $width ]]; then limit=$width; fi
piece_groups "$limit" "$width"
for ((i=0; i<limit; i++)); do
  [[ -f $original/Piece$i && ! -L $original/Piece$i ]]
  cmp "Piece$i" "$original/Piece$i"
done
[[ $(wc -l < measurements) == $((4 + (limit - 1) / width)) ]]
printf 'module\tstatus\tmax_rss_kib\tseconds\n'
cat measurements
echo "MATCH $mode $limit/$count"
