#!/bin/bash
# SPDX-License-Identifier: Apache-2.0
# Exercise reference naming with synthetic sources and a bounded substitute for AnTT.
set -euo pipefail
unset RATTLE_BOOTSTRAP_MIR_GROUP
export LC_ALL=C
root=$(realpath "${RATTLE_ROOT:-$(dirname "$0")/../rattle}")
work=$(mktemp -d --tmpdir="$(realpath "${TMPDIR:-/tmp}")")
trap 'rm -rf -- "$work"' EXIT
cd "$work"
unset TIME SKIPPED UNCOMPILED room JOB_MEMORY BATCH BATCH_BYTES RATTLE_BOOTSTRAP_SPLIT_MIR
unset RATTLE_BOOTSTRAP_PIECE_GROUP RATTLE_BOOTSTRAP_SURVEY_BATCH

mkdir -p reference/{mounts,stage0} bootstrap/mounts core bin
cp "$root"/reference/stage0/{stage0.sh,group-ends.sh} reference/stage0/
cp "$root"/bootstrap/{modules.sh,assembly-limits.sh} bootstrap/
touch reference/antt-project.json reference/stage0/imports
ln -s /bin/true reference/mounts/generate.sh
ln -s /bin/true bootstrap/mounts/generate.sh
echo 'core core/lib.rt' > crates

cat > bin/grep <<'SH'
#!/bin/bash
set -eu
case "${FAULT:-}:$*" in
  macro:*macro_rules!*) ;;
  part1:*'unread = none'*Part1_core*|part2:*'unread = none'*Part2_core*) ;;
  *) exec /usr/bin/grep "$@" ;;
esac
touch injected
exit 2
SH
cat > bin/cat <<'SH'
#!/bin/bash
set -eu
if [[ ${!#} = pieces/core.* && ( ${FAULT:-} = empty || ${FAULT:-} = prefix ) ]]; then
  touch injected
  if [[ $FAULT = prefix ]]; then head -c 12 "${!#}"; fi
  exit 17
fi
exec /usr/bin/cat "$@"
SH
cat > bin/wc <<'SH'
#!/bin/bash
set -eu
# Syntax counts individual regular files. Only naming consumes this pipe.
if [[ ${FAULT:-} = wc && $* = -c && -p /dev/stdin ]]; then
  /usr/bin/cat > /dev/null
  touch injected
  echo 12
  exit 17
fi
exec /usr/bin/wc "$@"
SH
cat > antt <<'SH'
#!/bin/bash
set -eu
if [[ $1 = check ]]; then exit 0; fi
[[ $1 = nf ]]
step=${@: -2:1}
name=${step#src/Step}
name=${name%.antt}
if [[ $name = Syntax100_core ]]; then echo '[]'; exit 0; fi
echo "$name" >> calls.names
case $name in
  Part1_core) echo 'record {failures = []; unread = some 1;}' ;;
  Part2_core) echo 'record {failures = []; unread = none;}' ;;
  Imported_core|Crate_core) echo 'record {failures = []; count = 0;}' ;;
  # Stop before MIR. Also bound any incorrect continuation beyond Part2.
  Ends) exit 17 ;;
  *) exit 19 ;;
esac
SH
chmod +x bin/{grep,cat,wc} antt
export PATH=$work/bin:$PATH ANTT=$work/antt JOBS=1

failures=0
run_case() {
  local kind=$1 bytes=$2 fault=$3 expected=$4 dir=$work/$1-$2-$3 status=0
  local head='// plain'
  if [[ $kind = macro ]]; then head='macro_rules! pick { () => { 0 }; } //'; fi
  printf '%-*s\n' "$((bytes - 1))" "$head" > core/lib.rt
  mkdir "$dir"
  : > "$dir/calls.names"
  WORK=$dir FAULT=$fault timeout -k 2 15 bash reference/stage0/stage0.sh --unproved crates app \
    > "$dir/log" 2>&1 || status=$?
  if [[ $fault != none && ! -e $dir/injected ]]; then
    echo "Fault not reached: $fault" >&2
    cat "$dir/log" >&2
    exit 1
  fi
  local actual
  actual=$(paste -sd' ' "$dir/calls.names")
  if [[ $status = 0 || $status -ge 124 && $status != 255 || -e app ||
        $actual != "$expected" || ! -s $dir/Syntax100_core ]]; then
    echo "Unexpected naming for $kind $bytes $fault (exit $status, calls: $actual)" >&2
    ((failures += 1))
    return
  fi
  if [[ $fault != none ]]; then
    [[ ! -e $dir/Crate_core && ! -e $dir/Imported_core ]]
    return
  fi
  local module=$dir/src/StepCrate_core.antt
  if ((bytes >= 400000)); then
    grep -q '^value = finish_crate .* Imported_core$' "$module"
    module=$dir/src/StepImported_core.antt
    grep -q '^value = import_crate ' "$module"
  else
    grep -q '^value = name_crate ' "$module"
  fi
  if [[ $kind = macro ]]; then
    grep -q '^value = read_part 600 ' "$dir"/src/StepPart1_core.antt
    grep -q '^value = read_part 600 .* (Part1_core ∷ \[\])$' "$dir"/src/StepPart2_core.antt
    grep -Fq '(Part1_core ∷ Part2_core ∷ [])' "$module"
  fi
}

run_case plain 399999 none 'Crate_core Ends'
run_case plain 400000 none 'Imported_core Crate_core Ends'
run_case macro 80 none 'Part1_core Part2_core Crate_core Ends'
run_case macro 400000 none 'Part1_core Part2_core Imported_core Crate_core Ends'
run_case macro 80 macro ''
run_case macro 80 part1 'Part1_core'
run_case macro 80 part2 'Part1_core Part2_core'
for fault in empty prefix wc; do
  run_case plain 400000 "$fault" ''
done
((failures == 0))
echo 'Reference naming checks passed.'
