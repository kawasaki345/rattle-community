#!/bin/bash
# SPDX-License-Identifier: Apache-2.0
# Exercise a later large import, its finish and recovery with a substitute checker.
set -euo pipefail
export LC_ALL=C
root=$(realpath "${RATTLE_ROOT:-$(dirname "$0")/../rattle}")
work=$(mktemp -d --tmpdir="$(realpath "${TMPDIR:-/tmp}")")
trap 'rm -rf -- "$work"' EXIT
cd "$work"

mkdir -p reference/{mounts,stage0} bootstrap/mounts core std small
cp "$root"/reference/stage0/{stage0.sh,group-ends.sh} reference/stage0/
cp "$root"/bootstrap/{modules.sh,assembly-limits.sh} bootstrap/
touch reference/antt-project.json reference/stage0/imports
ln -s /bin/true reference/mounts/generate.sh
ln -s /bin/true bootstrap/mounts/generate.sh
printf '%-399999s\n' '// core' > core/lib.rt
printf '%-400000s\n' '// std' > std/lib.rt
echo '// app' > small/lib.rt
printf '%s\n' 'core core/lib.rt' 'std std/lib.rt core' 'app small/lib.rt core std' > crates

cat > antt <<'SH'
#!/bin/bash
set -eu
if [[ $1 = check ]]; then
  echo "${!#}" >> checks
  if [[ $FAULT = "check-${!#}" ]]; then touch injected; exit 17; fi
  exit 0
fi
[[ $1 = nf ]]
name=${@: -2:1}
name=${name#src/Step}
name=${name%.antt}
case $name in
  Syntax100_*) echo '[]'; exit 0 ;;
esac
echo "$name" >> calls.names
case $name in
  *_core) count=0 ;;
  *_std) count=7 ;;
  Crate_app) count=12 ;;
  Ends) exit 17 ;; # Stop before MIR.
  *) exit 19 ;;
esac
errors='[]'
case $FAULT in
  "refuse-$name") touch injected; errors='1 ∷ []' ;;
  "count-$name") touch injected; count=9 ;;
esac
echo "record {failures = $errors; count = $count; own = λ x. empty; indexes = λ x. no_items}"
SH
chmod +x antt

drive() {
  local mode=$1 dir=$2 fault=$3 expected=$4 status=0
  mkdir -p "$dir"
  : > "$dir/calls.names"
  rm -f "$dir/injected"
  echo keep > app
  env -i PATH="$PATH" LC_ALL=C ANTT="$work/antt" JOBS=1 WORK="$work/$dir" \
    FAULT="$fault" RATTLE_BOOTSTRAP_SPLIT_NAMES="$mode" timeout -k 2 15 \
    bash reference/stage0/stage0.sh --unproved crates app > "$dir/log" 2>&1 || status=$?
  if [[ $fault = reject ]]; then
    [[ $status = 2 && -f app && $(<app) = keep && ! -s $dir/calls.names ]]
    grep -Fq "$expected" "$dir/log"
    return
  fi
  local actual
  actual=$(paste -sd' ' "$dir/calls.names")
  if [[ $status = 0 || ( $status -ge 124 && $status != 255 ) || -e app ||
        $actual != "$expected" || ( $fault != none && ! -e $dir/injected ) ]]; then
    echo "$dir $fault: exit $status, calls $actual" >&2
    cat "$dir/log" >&2
    exit 1
  fi
}

drive 4 missing reject RATTLE_BOOTSTRAP_SPLIT_NAMES
cp "$root/reference/stage0/split-names.sh" reference/stage0/

# A failed WORK setup must not publish in the caller's directory.
echo original > antt-project.json
echo keep > app
echo file > invalid-work
status=0
env -i PATH="$PATH" LC_ALL=C ANTT="$work/antt" JOBS=1 WORK="$work/invalid-work" \
  FAULT=none RATTLE_BOOTSTRAP_SPLIT_NAMES=4 timeout -k 2 15 \
  bash reference/stage0/stage0.sh --unproved crates app > invalid.log 2>&1 || status=$?
if [[ $status = 0 || $status -ge 124 || -e split-names-4 || -e src ||
      $(<antt-project.json) != original || ! -f app || $(<app) != keep ]]; then
  echo 'Invalid WORK did not stop safely' >&2
  cat invalid.log >&2
  exit 1
fi

core='LeftImported_core RightImported_core LeftCrate_core RightCrate_core'
parts='HeaderImported_std FirstImported_std SecondImported_std ThirdImported_std FourthImported_std'
finish='LeftCrate_std RightCrate_std Crate_app Ends'
drive 0 mode0 none 'Imported_core Crate_core Imported_std Crate_std Crate_app Ends'
drive 1 mode1 none "$core LeftImported_std RightImported_std $finish"
drive 4 mode4 none "$core $parts $finish"

src=mode4/src
for side in Header First Second Third Fourth; do
  projection=${side,,}_part
  if [[ $side = Header ]]; then projection=named_header; fi
  name=${side}Imported_std
  step=$src/Step$name.antt
  [[ -s mode4/$name && -s $src/$name.antt ]]
  grep -Fxq "src/$name.antt" mode4/checks
  grep -Fxq "from Build.$name use value as $name" "$src/Imported_std.antt"
  grep -q "^value = $projection (import_crate .*Crate_core.*Syntax100_std" "$step"
  sed -n "s/^value = $projection //p" "$step" > "$side.term"
  if [[ $side != Header ]]; then cmp Header.term "$side.term"; fi
done
grep -Fxq "value = join_parts $parts" "$src/Imported_std.antt"
grep -Fxq 'src/Imported_std.antt' mode4/checks
for name in Imported_core Crate_core Crate_std; do
  grep -Fxq "value = join_table Left$name Right$name" "$src/$name.antt"
done
for side in Left Right; do
  grep -q "^value = ${side,,}_table (finish_crate .* Imported_std)$" "$src/Step${side}Crate_std.antt"
done

# A failed header must stop before the first table. Its count is the
# reference for every table, including the first.
drive 4 header refuse-HeaderImported_std "$core HeaderImported_std"
[[ ! -e header/HeaderImported_std && ! -e header/src/HeaderImported_std.antt ]]
drive 4 header-check check-src/HeaderImported_std.antt "$core HeaderImported_std"
drive 4 header-count count-HeaderImported_std "$core HeaderImported_std FirstImported_std"
[[ ! -e header-count/src/FirstImported_std.antt && ! -e header-count/src/Imported_std.antt ]]

# The completed prefix survives refusal. No failed quarter or join is reusable.
drive 4 retry refuse-ThirdImported_std "$core HeaderImported_std FirstImported_std SecondImported_std ThirdImported_std"
[[ ! -e retry/ThirdImported_std && ! -e retry/src/ThirdImported_std.antt && ! -e retry/src/Imported_std.antt ]]
drive 4 retry none "ThirdImported_std FourthImported_std $finish"
cmp "$src/Imported_std.antt" retry/src/Imported_std.antt
drive 4 mismatch count-FourthImported_std "$core $parts"
[[ ! -e mismatch/src/Imported_std.antt ]]
drive 4 refused check-src/Imported_std.antt "$core $parts"

for old in 0 1 4; do
  for new in 0 1 4; do
    if [[ $old != "$new" ]]; then drive "$new" "mode$old" reject 'fresh WORK'; fi
  done
done
# When core is small and the header fails, the only evidence of splitting
# is the header step. Losing the marker must not permit reuse in any mode.
echo '// small core' > core/lib.rt
drive 4 interrupted refuse-HeaderImported_std 'Crate_core HeaderImported_std'
[[ -s interrupted/src/StepHeaderImported_std.antt && ! -e interrupted/src/StepFirstImported_std.antt ]]
rmdir interrupted/split-names-4
for mode in 0 1 4; do drive "$mode" interrupted reject 'fresh WORK'; done

echo 'Stage 0 four-way import checks passed.'
