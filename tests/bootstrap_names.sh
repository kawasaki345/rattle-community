#!/bin/bash
# SPDX-License-Identifier: Apache-2.0
# Exercise reference naming with synthetic sources and a bounded substitute for AnTT.
set -euo pipefail
unset RATTLE_BOOTSTRAP_MIR_GROUP RATTLE_BOOTSTRAP_MIR_RETRY RATTLE_BOOTSTRAP_SPLIT_NAMES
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
  index:*src/Lib.antt) /usr/bin/grep "$@" || : ;;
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
if [[ $1 = check ]]; then
  if [[ $FAULT = "check-${!#}" ]]; then touch injected; exit 17; fi
  case ${!#} in
    *src/Imported_core.antt|*src/Crate_core.antt)
      [[ -s ${!#} ]]
      basename "${!#}" >> checks.names ;;
  esac
  exit 0
fi
[[ $1 = nf ]]
step=${@: -2:1}
name=${step#src/Step}
name=${name%.antt}
if [[ $name = Syntax100_core || $name = Syntax100_app ]]; then
  echo "$name" >> calls.syntax
  echo '[]'
  exit 0
fi
echo "$name" >> calls.names
case $name in
  Part1_core) echo 'record {failures = []; unread = some 1;}' ;;
  Part2_core) echo 'record {failures = []; unread = none;}' ;;
  Imported_core|Crate_core) echo 'record {failures = []; count = 0;}' ;;
  LeftImported_core|RightImported_core|LeftCrate_core|RightCrate_core)
    count=0 errors='[]'
    case $FAULT in
      "fail-$name") touch injected; echo partial; exit 17 ;;
      "refuse-$name") touch injected; errors='1 ∷ []' ;;
      "count-$name") touch injected; count=1 ;;
      "malformed-$name") touch injected; count=00 ;;
      "nul-$name") touch injected; printf 'record {failures = []; count = 0\000; own = λ x. empty; indexes = λ x. no_items}\n'; exit 0 ;;
    esac
    echo "record {failures = $errors; count = $count; own = λ x. empty; indexes = λ x. no_items}" ;;
  Crate_app) echo 'record {failures = []; count = 7;}' ;;
  # The mixed plan reaches the second crate. Other cases stop before MIR.
  Ends) [[ -f src/Crate_app.antt ]] || exit 17; echo '4 ∷ 7 ∷ 9 ∷ []' ;;
  Mir0|Mir4|Mir7) echo '[]' ;;
  BuiltIn) exit 17 ;;
  *) exit 19 ;;
esac
SH
chmod +x bin/{grep,cat,wc} antt
export PATH=$work/bin:$PATH ANTT=$work/antt JOBS=1

failures=0
invoke() {
  local dir=$1 fault=$2 expected=$3 status=0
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
    echo "Unexpected naming for $dir $fault (exit $status, calls: $actual)" >&2
    ((failures += 1))
    return
  fi
}

run_case() {
  local kind=$1 bytes=$2 fault=$3 expected=$4 dir=$work/$1-$2-$3-${RATTLE_BOOTSTRAP_SPLIT_NAMES-unset}
  local head='// plain'
  if [[ $kind = macro ]]; then head='macro_rules! pick { () => { 0 }; } //'; fi
  printf '%-*s\n' "$((bytes - 1))" "$head" > core/lib.rt
  mkdir "$dir"
  invoke "$dir" "$fault" "$expected"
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

# Simulate an interruption between publishing a module and registering it.
# Reconstruct the missing entries from checked raw data, even for stale files.
check_recovery() {
  local dir=$1 index=$1/src/Lib.antt name pass count
  local modules=(Syntax100_core Part1_core Imported_core Crate_core)
  for name in "${modules[@]}"; do
    cp "$dir/$name" "$dir/$name.raw"
    cp "$dir/src/$name.antt" "$dir/$name.expected"
    echo stale > "$dir/src/$name.antt"
    sed -i "/^pub mod $name$/d" "$index"
  done
  for pass in recovery intact; do
    invoke "$dir" none Ends
    for name in "${modules[@]}"; do
      if ! count=$(grep -Fxc "pub mod $name" "$index") || [[ $count != 1 ]] ||
         ! cmp -s "$dir/$name.expected" "$dir/src/$name.antt" ||
         ! cmp -s "$dir/$name.raw" "$dir/$name"; then
        echo "Unexpected cached $name on $pass" >&2
        ((failures += 1))
      fi
    done
  done

  cp "$index" "$dir/index"
  echo 'pub mod Part2_core' >> "$index"
  invoke "$dir" none ''

  # A count printed before a read error cannot establish uniqueness.
  cp "$dir/index" "$index"
  invoke "$dir" index ''
  cmp "$dir/index" "$index"

  # mv would put the newly rendered file inside a directory and then
  # register the directory as a module. Never follow a link on recovery.
  local module=$dir/src/Part1_core.antt target
  sed -i '/^pub mod Part1_core$/d' "$index"
  cp "$index" "$dir/missing"
  mv "$module" "$dir/saved"
  mkdir "$dir/target"
  for target in target saved absent; do
    ln -s "$dir/$target" "$module"
    invoke "$dir" none ''
    [[ -L $module && ! -e $dir/target/Part1_core.new ]]
    cmp "$dir/missing" "$index"
    unlink "$module"
  done
  mkdir "$module"
  invoke "$dir" none ''
  [[ ! -e $module/Part1_core.new ]]
  cmp "$dir/missing" "$index"
  rmdir "$module"
  mv "$dir/saved" "$module"
  cp "$dir/index" "$index"
  # A partial final line must not become part of the next registration.
  truncate -s -1 "$index"
  cp "$index" "$dir/partial"
  invoke "$dir" none ''
  cmp "$dir/partial" "$index"
  echo Syntax100_core | cmp - "$dir/calls.syntax"
}

run_case plain 399999 none 'Crate_core Ends'
run_case plain 400000 none 'Imported_core Crate_core Ends'
run_case macro 80 none 'Part1_core Part2_core Crate_core Ends'
run_case macro 400000 none 'Part1_core Part2_core Imported_core Crate_core Ends'
check_recovery "$work/macro-400000-none-unset"
run_case macro 80 macro ''
run_case macro 80 part1 'Part1_core'
run_case macro 80 part2 'Part1_core Part2_core'
for fault in empty prefix wc; do
  run_case plain 400000 "$fault" ''
done

# Unset and explicit zero do not require the split helper.
RATTLE_BOOTSTRAP_SPLIT_NAMES=0 run_case plain 400000 none 'Imported_core Crate_core Ends'

reject_option() {
  local status=0
  echo keep > app
  WORK=$work/rejected RATTLE_BOOTSTRAP_SPLIT_NAMES=$1 timeout -k 2 15 \
    bash reference/stage0/stage0.sh --unproved crates app > rejected.log 2>&1 || status=$?
  [[ $status = 2 && -f app && $(<app) = keep ]]
  grep -Fq RATTLE_BOOTSTRAP_SPLIT_NAMES rejected.log
  rm app
}

reject_option 1
cp "$root/reference/stage0/split-names.sh" reference/stage0/
for bad in '' 2 01 '1 '; do reject_option "$bad"; done
export RATTLE_BOOTSTRAP_SPLIT_NAMES=1
run_case plain 399999 none 'Crate_core Ends'

halves=(LeftImported_core RightImported_core LeftCrate_core RightCrate_core)
check_joined() {
  local dir=$1 name side
  for name in Imported_core Crate_core; do
    [[ ! -e $dir/$name ]]
    grep -Fxq "$name.antt" "$dir/checks.names"
    grep -Eq "^value = .*join_table.*Left$name.*Right$name" "$dir/src/$name.antt"
    for side in Left Right; do
      [[ -s $dir/$side$name && -s $dir/src/$side$name.antt ]]
      grep -q "^value = ${side,,}_table (" "$dir/src/Step$side$name.antt"
    done
    sed 's/^value = left_table /value = right_table /' "$dir/src/StepLeft$name.antt" |
      cmp - "$dir/src/StepRight$name.antt"
  done
}

# Ends deliberately fails after the last successful naming step.
for bytes in 400000 400001; do
  printf '%-*s\n' "$((bytes - 1))" '// plain' > core/lib.rt
  mkdir "split-$bytes"
  invoke "$work/split-$bytes" none "${halves[*]} Ends"
  check_joined "$work/split-$bytes"
done

# A failed or refused result must not become a completed half. On retry
# evaluate only the missing suffix with exactly the same input and mode.
for i in "${!halves[@]}"; do
  half=${halves[i]}
  dir=$work/refuse-$half
  mkdir "$dir"
  invoke "$dir" "refuse-$half" "${halves[*]:0:i+1}"
  [[ ! -e $dir/$half && ! -e $dir/src/$half.antt ]]
  invoke "$dir" none "${halves[*]:i} Ends"
  check_joined "$dir"
done

for fault in fail-RightImported_core count-RightImported_core count-RightCrate_core; do
  dir=$work/$fault
  mkdir "$dir"
  if [[ $fault = *Imported_core ]]; then
    invoke "$dir" "$fault" "${halves[*]:0:2}"
    if [[ $fault = fail-* ]]; then [[ ! -e $dir/RightImported_core ]]; fi
  else
    invoke "$dir" "$fault" "${halves[*]}"
  fi
done

for step in LeftImported_core Imported_core RightCrate_core Crate_core; do
  dir=$work/check-$step
  mkdir "$dir"
  case $step in
    LeftImported_core) expected=${halves[0]} ;;
    Imported_core) expected=${halves[*]:0:2} ;;
    *) expected=${halves[*]} ;;
  esac
  invoke "$dir" "check-src/$step.antt" "$expected"
done
mkdir malformed
invoke "$work/malformed" malformed-LeftImported_core LeftImported_core
mkdir nul
invoke "$work/nul" nul-LeftImported_core LeftImported_core
[[ ! -e nul/src/LeftImported_core.antt ]]

# A change of representation must not silently mix existing modules.
for mode in 0 1; do
  if [[ $mode = 0 ]]; then dir=$work/split-400001; else dir=$work/plain-400000-none-0; fi
  echo keep > app
  status=0
  WORK=$dir RATTLE_BOOTSTRAP_SPLIT_NAMES=$mode FAULT=none timeout -k 2 15 \
    bash reference/stage0/stage0.sh --unproved crates app > rejected.log 2>&1 || status=$?
  [[ $status = 2 && -f app && $(<app) = keep ]]
  grep -Fq 'fresh WORK' rejected.log
  rm app
done

# Only the large crate has a split result. Its second range must still
# use core, and the first range after the boundary must use app.
mkdir small mixed
echo '// small' > small/lib.rt
echo 'app small/lib.rt core' >> crates
invoke "$work/mixed" none "${halves[*]} Crate_app Ends Mir0 Mir4 Mir7 BuiltIn"
check_joined "$work/mixed"
grep -Fxq 'value = translate_batch Seen_core 0 4' mixed/src/StepMir0.antt
grep -Fxq 'value = translate_batch Seen_core 4 7' mixed/src/StepMir4.antt
grep -Fxq 'value = translate_batch Seen_app 7 9' mixed/src/StepMir7.antt

((failures == 0))
echo 'Reference naming checks passed.'
