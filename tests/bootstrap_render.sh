#!/bin/bash
# SPDX-License-Identifier: Apache-2.0
# A failed renderer must leave the raw result reusable, without publishing a prefix.
set -euo pipefail
unset TIME room
export LC_ALL=C
root=$(realpath "${RATTLE_ROOT:-$(dirname "$0")/../rattle}")
work=$(mktemp -d --tmpdir="$(realpath "${TMPDIR:-/tmp}")")
trap 'rm -rf -- "$work"' EXIT
cd "$work"

# Run the real functions with errexit in a fresh shell on each attempt.
awk '
  /^(with_strings|step)\(\) \{$/ { copying = 1; count++ }
  copying { print; if ($0 == "}") copying = 0 }
  END { if (count != 2 || copying) exit 1 }
' "$root/reference/stage0/stage0.sh" > render
cat >> render <<'SH'
declare -F with_strings step > /dev/null
source "$modules"
step Raw "$1" <<< input
SH
bash -n render
export modules=$root/bootstrap/modules.sh imports=$work/imports ANTT=$work/antt
echo '-- imports' > imports
echo 'record {failures = []; own = (104 ∷ 105 ∷ [])} {s = 7}' > original
cat > antt <<'SH'
#!/bin/bash
set -eu
[[ $1 = nf && ${@: -2:1} = src/StepRaw.antt ]]
echo nf >> calls
cat ../original
SH

# Drain the producer's input and return a nonempty prefix before failing.
mkdir bin
cat > bin/sed <<'SH'
#!/bin/bash
set -eu
tool=${0##*/}
if [[ $tool = "$FAULT" && ( $tool = sed && ${!#} = Raw ||
                            $tool = awk && $1 = *'function flush()'* ) ]]; then
  "/usr/bin/$tool" "$@" > full
  head -c 12 full | tee injected
  exit 17
fi
exec "/usr/bin/$tool" "$@"
SH
ln -s sed bin/awk
chmod +x antt bin/sed
export PATH=$work/bin:$PATH

failures=0
run_case() {
  local type=$1 fault=$2 status=0
  export WORK=$work/$type-$fault
  mkdir -p "$WORK/src"
  cd "$WORK"
  touch src/Lib.antt
  FAULT=$fault timeout 10 bash -euo pipefail ../render "$type" || status=$?
  [[ -s injected && $status -ne 0 && $status -ne 124 && $status -ne 137 ]]
  cmp ../original Raw
  if [[ -e src/Raw.antt ]] || ! echo 'pub mod StepRaw' | cmp -s - src/Lib.antt; then
    echo "$type/$fault published an incomplete module" >&2
    ((failures += 1))
  fi

  FAULT=none timeout 10 bash -euo pipefail ../render "$type"
  cmp ../original Raw
  echo nf | cmp - calls
  {
    cat ../imports
    echo "abbrev pub value : $type"
    if [[ $type = Translated || $type = List* ]]; then
      echo 'value = record {failures = []; own = (104 ∷ 105 ∷ [])}'
    else
      echo 'value = record {failures = []; own = (text "hi" ++ [])} '
    fi
  } > expected
  if ! cmp -s expected src/Raw.antt ||
     ! printf 'pub mod StepRaw\npub mod Raw\n' | cmp -s - src/Lib.antt; then
    echo "$type/$fault did not recover the complete module" >&2
    ((failures += 1))
  fi
}

for type in Parsed Part Named; do
  run_case "$type" sed
  run_case "$type" awk
done
run_case 'List Definition' sed
run_case Translated sed
((failures == 0))
echo 'Stage 0 module rendering checks passed.'
