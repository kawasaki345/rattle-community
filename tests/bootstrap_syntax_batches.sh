#!/bin/bash
# SPDX-License-Identifier: Apache-2.0
# Exercise the syntax-to-names handoff across the first four-digit batch.
set -euo pipefail
export LC_ALL=C
root=$(realpath -e "${RATTLE_ROOT:-$(dirname "$0")/../rattle}")
work=$(mktemp -d --tmpdir="$(realpath -e "${TMPDIR:-/tmp}")")
trap 'rm -rf -- "$work"' EXIT
cd "$work"

mkdir -p reference/{mounts,stage0} bootstrap/mounts core more_core core_more
cp "$root"/reference/stage0/{stage0.sh,group-ends.sh} reference/stage0/
cp "$root"/bootstrap/{modules.sh,assembly-limits.sh} bootstrap/
touch reference/antt-project.json reference/stage0/imports core/lib.rt more_core/lib.rt core_more/lib.rt
ln -s /bin/true reference/mounts/generate.sh
ln -s /bin/true bootstrap/mounts/generate.sh
printf '%s\n' 'core core/lib.rt' 'more_core more_core/lib.rt core' 'core_more core_more/lib.rt core more_core' > crates

# Keep the real driver's numbering and selection logic. Repeat a single
# 30 kB file and its size instead of generating and measuring 901 files.
cat >> bootstrap/modules.sh <<'SH'
awk() {
  local count piece i
  case ${2:-} in
    stem=pieces/core.1.) count=901 ;;
    stem=pieces/more_core.1.) count=2 ;;
    *) command awk "$@"; return ;;
  esac
  piece=${2#stem=}1
  printf '%-30000s' '// file' > "$piece"
  for ((i=0; i<count; i++)); do echo "$piece"; done
}
wc() {
  if [[ $* = -c && ${piece:-} = @(pieces/core.1.1|pieces/more_core.1.1) ]]; then
    echo 30000
  else
    command wc "$@"
  fi
}

# Run the actual parse and register_module at both boundaries. Substitute
# empty modules for the intervening jobs to avoid hundreds of checker runs.
each() {
  local batch
  [[ $1 = parse ]]
  while read -r batch; do
    case $batch in
      Syntax[1-9][0-9][0-9]_core)
        if [[ $batch != Syntax100_core ]]; then
          [[ ! -e src/$batch.antt ]] || continue
          printf 'abbrev pub value : Parsed\nvalue = []\n' > "src/$batch.antt"
          echo "pub mod $batch" >> src/Lib.antt
          continue
        fi ;;
    esac
    parse "$batch"
  done
}
SH
cat > antt <<'SH'
#!/bin/bash
set -eu
if [[ $1 = check ]]; then exit 0; fi
[[ $1 = nf ]]
case ${@: -2:1} in
  src/StepSyntax*.antt) echo '[]' ;;
  src/StepCrate_*.antt) echo 'record {failures = []; count = 0;}' ;;
  src/StepEnds.antt) touch reached; exit 17 ;;
  *) exit 19 ;;
esac
SH
chmod +x antt

drive() {
  local status=0
  rm -f run/reached
  echo keep > app
  env -i PATH="$PATH" LC_ALL=C ANTT="$work/antt" JOBS=1 WORK="$work/run" \
    timeout -k 2 30 bash reference/stage0/stage0.sh --unproved crates app > log 2>&1 || status=$?
  if [[ ${1:-} = reject ]]; then
    [[ $status = 2 && ! -e run/reached && -f app && $(<app) = keep ]]
    grep -Fq 'fresh WORK' log
  elif [[ $status != 255 || ! -e run/reached || -e app ]]; then
    cat log >&2
    exit 1
  fi
}

check_crate() {
  local step=run/src/StepCrate_$1.antt batch terms
  shift
  for batch; do echo "from Build.$batch use value as $batch"; done > expected
  grep '^from Build\.Syntax' "$step" | diff -u expected -
  printf -v terms '%s ∷ ' "$@"
  grep -F "files_of (${terms}[])" "$step" > /dev/null
}
for pass in first retry; do
  drive
  printf 'pub mod %s\n' Syntax{100..1000}_core Syntax{100,101}_more_core Syntax100_core_more | sort > expected
  grep '^pub mod Syntax' run/src/Lib.antt | sort | cmp expected -
  [[ -s run/src/StepSyntax1000_core.antt && -s run/src/Syntax1000_core.antt ]]
  check_crate core Syntax{100..1000}_core
  check_crate more_core Syntax{100,101}_more_core
  check_crate core_more Syntax100_core_more
done

# Old workspaces can have every syntax batch but an incomplete cached crate.
[[ -s run/Syntax1000_core.list ]]
rmdir run/.syntax-wide
drive reject
echo 'Stage 0 syntax batch order checks passed.'
