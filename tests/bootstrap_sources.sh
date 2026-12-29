#!/bin/bash
# SPDX-License-Identifier: Apache-2.0
# Exercise the reference driver's byte conversion and syntax retries without AnTT.
set -euo pipefail
unset RATTLE_BOOTSTRAP_MIR_GROUP RATTLE_BOOTSTRAP_MIR_RETRY RATTLE_BOOTSTRAP_SPLIT_NAMES
export LC_ALL=C
root=$(realpath "${RATTLE_ROOT:-$(dirname "$0")/../rattle}")
work=$(mktemp -d --tmpdir="$(realpath "${TMPDIR:-/tmp}")")
trap 'rm -rf -- "$work"' EXIT
cd "$work"
unset TIME SKIPPED UNCOMPILED room JOB_MEMORY

mkdir -p reference/{mounts,stage0} bootstrap/mounts core bin
cp "$root"/reference/stage0/{stage0.sh,group-ends.sh} reference/stage0/
cp "$root"/bootstrap/{modules.sh,assembly-limits.sh} bootstrap/
touch reference/antt-project.json reference/stage0/imports core/empty.rt
ln -s /bin/true reference/mounts/generate.sh
ln -s /bin/true bootstrap/mounts/generate.sh
printf 'core core/lib.rt\n' > crates
printf '// αβγ "quoted" \\\n// %080d\n// final line\n' 1 > core/alpha.rt
printf '// root\n' > core/lib.rt

# Only alpha spans multiple od rows. Dropping the later rows leaves a legal
# prefix, followed by two more files in the same parse_pieces call.
cat > bin/od <<'SH'
#!/bin/bash
set -eu
tool=${0##*/}
if [[ $tool != "$FAULT" || ( $tool = sed && $1 != -E ) ]]; then
  exec "/usr/bin/$tool" "$@"
fi
"/usr/bin/$tool" "$@" > dump
if [[ $(wc -l < dump) -gt 1 && ( $MODE = always || -n ${room:-} ) ]]; then
  echo "$tool" >> faults
  head -n 1 dump
  exit 17
fi
cat dump
SH
ln -s od bin/sed
# The names step deliberately stops the driver after a successful syntax run.
cat > antt <<'SH'
#!/bin/bash
set -eu
if [[ $1 = check ]]; then exit 0; fi
[[ $1 = nf ]]
case ${*: -2:1} in
  src/StepSyntax*.antt)
    echo "${room:-serial}" >> evaluated
    cat "${*: -2:1}" >> observed
    echo '[]' ;;
  src/StepCrate_core.antt) touch reached-names; exit 17 ;;
  *) exit 1 ;;
esac
SH
chmod +x bin/od antt
export PATH=$work/bin:$PATH ANTT=$work/antt

# Derive the entire expected term independently of the driver's pieces.
python3 - <<'PY' > expected
from pathlib import Path

terms = []
for path in sorted(Path("core").glob("*.rt")):
    module = "[]" if path.stem == "lib" else f'text "{path.stem}" ∷ []'
    data = path.read_bytes()
    rows = "".join("[ " + ", ".join(map(str, data[i : i + 64])) + " ],"
                   for i in range(0, len(data), 64))
    terms.append(f"({module}, joined [ {rows} ]),")
print("abbrev pub value : Parsed")
print("value = parse_pieces [ " + "".join(terms) + " ]")
PY

failures=0
run_case() {
  local jobs=$1 tool=$2 mode=$3 run=$work/$1-$2-$3 status=0 expected_faults=0
  mkdir "$run"
  : > "$run/faults"
  WORK=$run JOBS=$jobs FAULT=$tool MODE=$mode \
    bash reference/stage0/stage0.sh --unproved crates app 2> "$run/log" || status=$?
  case $mode in
    always) expected_faults=$jobs ;;
    retry) expected_faults=1 ;;
  esac
  if [[ $status != 0 && ! -e app && $(wc -l < "$run/faults") = "$expected_faults" ]]; then
    if [[ $mode = always ]]; then
      if [[ ! -e $run/evaluated && ! -e $run/reached-names && ! -e $run/Syntax100_core &&
            ! -e $run/src/Syntax100_core.antt && ! -e $run/src/StepSyntax100_core.antt ]]; then
        return
      fi
    elif [[ -e $run/reached-names && -e $run/Syntax100_core && -e $run/src/Syntax100_core.antt ]] &&
         cmp -s expected "$run/observed" &&
         [[ $mode != retry || $(< "$run/evaluated") = serial ]]; then
      return
    fi
  fi
  echo "Unexpected syntax result for JOBS=$jobs $tool $mode (status $status)" >&2
  cat "$run/log" >&2
  ((failures += 1))
}

for jobs in 1 2; do
  run_case "$jobs" none normal
  for tool in od sed; do
    run_case "$jobs" "$tool" always
    if [[ $jobs = 2 ]]; then run_case "$jobs" "$tool" retry; fi
  done
done
((failures == 0))
