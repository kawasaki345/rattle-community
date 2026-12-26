#!/bin/bash
# Compare the plans on trusted stage 1 outputs without rebuilding the compiler.
set -euo pipefail
export LC_ALL=C
root=$(realpath "${RATTLE_ROOT:-$(dirname "$0")/../rattle}")
here=$(realpath "$root/reference/stage0")
original=$root/build/stage1/bootstrap.work
export ANTT=$root/build/cargo/release/antt imports=$here/imports
source "$root/bootstrap/modules.sh"
source "$here/group-ends.sh"

work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
export ANTT_CACHE_DIR=$work/cache
# Each invocation gets its own child rusage, including on cache hits.
measure() {
  python3 - "$@" <<'PY'
import resource
import subprocess
import sys
import time

start = time.monotonic()
result = subprocess.run([*sys.argv[1:], "-j", "1"], stdin=subprocess.DEVNULL)
with open("../measurements", "a") as log:
    print(sys.argv[-2], resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss,
          round(time.monotonic() - start, 3), file=log)
sys.exit(result.returncode)
PY
}
TIME=measure

crates=()
while read -r name _; do
  crates+=("Crate_$name")
done < "$root/build/stage1/bootstrap.crates"
for mode in whole grouped; do
  mkdir -p "$work/$mode/src"
  cd "$work/$mode"
  # A retained work directory may predate the optional helper. Use the current
  # stage 0 definitions for both routes. All other mounts must still resolve.
  python3 - "$original/antt-project.json" "$here" <<'PY'
import json
import sys
from pathlib import Path

project = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
project["mounts"]["RattleStage0"] = sys.argv[2]
Path("antt-project.json").write_text(json.dumps(project), encoding="utf-8")
PY
  for module in "${crates[@]}" Every; do
    cp "$original/src/$module.antt" src/
    echo "pub mod $module" >> src/Lib.antt
  done
  echo "$mode (module, max RSS in KiB, wall seconds)" >> ../measurements
  if [[ $mode == whole ]]; then
    echo "batch_ends ${SOURCE_BYTES:-6000} Every" | evaluate Ends 'List ℕ' Every
  else
    grouped_ends "${SOURCE_BYTES:-6000}" "${crates[@]}"
  fi
  cmp "$original/Ends" Ends
done
cat "$work/measurements"
sha256sum Ends
echo "Both plans match the saved normal form."
