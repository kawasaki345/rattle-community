#!/bin/bash
# Compare the plans on trusted stage 1 outputs without rebuilding the compiler.
# Modified by Rattle Community to measure prewarming and replay split crates and group widths.
set -euo pipefail
export LC_ALL=C

usage() {
  echo "usage: $0 [--planner whole|grouped] [--prewarm all|crate] [--group-width 1|2|4|8] [--process-memory NMiB|NGiB]" >&2
  exit 2
}

planner= width= prewarm=
# modules.sh passes room to nf before the module and value name. Ignore
# inherited limits so only an explicit option changes this replay.
unset room
while (($#)); do
  (($# >= 2)) || usage
  case $1 in
    --planner)
      [[ -z $planner && ( $2 = whole || $2 = grouped ) ]] || usage
      planner=$2 ;;
    --prewarm)
      [[ -z $prewarm && ( $2 = all || $2 = crate ) ]] || usage
      prewarm=$2 ;;
    --group-width)
      [[ -z $width && $2 =~ ^[1248]$ ]] || usage
      width=$2 ;;
    --process-memory)
      [[ ! -v room && $2 =~ ^[1-9][0-9]*(MiB|GiB)$ ]] || usage
      room=$2 ;;
    *) usage ;;
  esac
  shift 2
done
[[ $planner != whole || -z $width ]] || usage
width=${width:-8}

root=$(realpath "${RATTLE_ROOT:-$(dirname "$0")/../rattle}")
here=$(realpath "$root/reference/stage0")
original=$root/build/stage1/bootstrap.work
export ANTT=$root/build/cargo/release/antt imports=$here/imports
source "$root/bootstrap/modules.sh"
source "$here/group-ends.sh"

work=$(mktemp -d --tmpdir="$(realpath "${TMPDIR:-/tmp}")")
trap 'rm -rf -- "$work"' EXIT
# Each invocation gets its own child rusage, including on cache hits.
measure() {
  python3 - "$@" <<'PY'
import resource
import subprocess
import sys
import time

args = sys.argv[1:]
prewarm = args[1] == "check"
module = args[-1] if prewarm else args[-2]
if not prewarm:
    args.extend(["-j", "1"])
start = time.monotonic()
result = subprocess.run(args, stdin=subprocess.DEVNULL)
row = (module, result.returncode, resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss,
       round(time.monotonic() - start, 3))
if prewarm:
    print(*row, file=sys.stderr if result.returncode else sys.stdout)
else:
    with open("measurements", "a") as log:
        print(*row, file=log)
    if result.returncode:
        print(*row, file=sys.stderr)
    else:
        with open(3, "w", closefd=False) as report:
            print(*row, file=report)
sys.exit(result.returncode)
PY
}
TIME=measure

crates=()
while read -r name _; do
  crates+=("Crate_$name")
done < "$root/build/stage1/bootstrap.crates"
mkdir -p "$work/project/src" "$work/seed"
cd "$work/project"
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
  [[ $module = Crate_* ]] || continue
  # Follow the generated join, ignoring unrelated retained files. Import
  # declarations may be reordered, but the join arguments are positional.
  if lines=$(grep -E '^(from Build\.|value = join_)' "src/$module.antt"); then
    if [[ $lines == *"value = join_parts "* ]]; then
      join=join_parts
      parts=("Header$module" "First$module" "Second$module" "Third$module" "Fourth$module")
    else
      join=join_table
      parts=("Left$module" "Right$module")
    fi
    actual=$(sort <<< "$lines")
    expected=$({
      for part in "${parts[@]}"; do echo "from Build.$part use value as $part"; done
      echo "value = $join ${parts[*]}"
    } | sort)
    if [[ $actual != "$expected" ]]; then
      echo "error: inconsistent split imports or join for $module" >&2
      exit 1
    fi
    for part in "${parts[@]}"; do
      file=$original/src/$part.antt
      if [[ ! -f $file || ! -s $file ]]; then
        echo "error: missing or empty split module $part" >&2
        exit 1
      fi
      cp "$file" src/
      echo "pub mod $part" >> src/Lib.antt
    done
  elif [[ $? != 1 ]]; then
    exit 1
  fi
done

# Measure the common seed separately. Checking a crate as the main file
# need not cache its compiled module, so load it as an import instead.
warm_named_module() {
  ANTT_CACHE_DIR=$work/seed measure "$ANTT" check -j 1 --step-limit 400000000000 --memory-limit 256GiB \
    ${room:+--process-memory "$room"} "src/$1.antt"
}

echo "prewarm (module, exit status, max RSS in KiB, wall seconds)"
if [[ $prewarm == crate ]]; then
  for module in "${crates[@]}"; do
    echo "from Build.$module use value as $module" > "src/Load$module.antt"
    echo "pub mod Load$module" >> src/Lib.antt
    warm_named_module "Load$module"
    if [[ ! -s $work/seed/Build.$module.oantt ]]; then
      echo "error: prewarming did not cache $module" >&2
      exit 1
    fi
  done
fi
warm_named_module Every
artifact=$(find "$work/seed" -type f -name '*.oantt' -size +0c -print -quit)
[[ -n $artifact ]] || { echo "error: prewarming produced no checked module" >&2; exit 1; }

# run_nf redirects both standard streams. Preserve each completed row even
# when a later evaluation exits before the invocation count check.
exec 3>&1
for mode in whole grouped; do
  [[ -z $planner || $mode = "$planner" ]] || continue
  cp -a --reflink=auto "$work/project" "$work/$mode"
  cd "$work/$mode"
  export ANTT_CACHE_DIR=$PWD/cache
  cp -a --reflink=auto "$work/seed" "$ANTT_CACHE_DIR"
  echo "$mode (module, exit status, max RSS in KiB, wall seconds)"
  if [[ $mode == whole ]]; then
    expected=1
    echo "batch_ends ${SOURCE_BYTES:-6000} Every" | evaluate Ends 'List ℕ' Every
  else
    expected=$(( (${#crates[@]} + width - 1) / width + 1 ))
    grouped_ends_with_width "$width" "${SOURCE_BYTES:-6000}" "${crates[@]}"
  fi
  [[ $(wc -l < measurements) -eq $expected ]] || { echo "error: wrong $mode invocation count" >&2; exit 1; }
  cmp "$original/Ends" Ends
done
sha256sum Ends
if [[ -n $planner ]]; then
  echo "The $planner plan matches the saved normal form."
else
  echo "Both plans match the saved normal form."
fi
