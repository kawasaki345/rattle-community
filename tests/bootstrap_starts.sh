#!/bin/bash
# SPDX-License-Identifier: Apache-2.0
# Validate crate counts against the complete MIR plan before the first job.
set -euo pipefail
export LC_ALL=C
root=$(realpath "${RATTLE_ROOT:-$(dirname "$0")/../rattle}")
work=$(mktemp -d --tmpdir="$(realpath "${TMPDIR:-/tmp}")")
trap 'rm -rf -- "$work"' EXIT
cd "$work"

mkdir -p reference/{mounts,stage0} bootstrap/mounts core mid app bin
cp "$root"/reference/stage0/{stage0.sh,group-ends.sh} reference/stage0/
cp "$root"/bootstrap/{modules.sh,assembly-limits.sh} bootstrap/
touch reference/antt-project.json reference/stage0/imports {core,mid,app}/lib.rt
ln -s /bin/true reference/mounts/generate.sh
ln -s /bin/true bootstrap/mounts/generate.sh
printf '%s\n' 'core core/lib.rt' 'mid mid/lib.rt core' 'app app/lib.rt core mid' > crates

cat > bin/head <<'SH'
#!/bin/bash
set -eu
if [[ $LABEL = read-error && ${!#} = Crate_mid ]]; then
  /usr/bin/head "$@"
  touch injected
  exit 17
fi
exec /usr/bin/head "$@"
SH
cat > antt <<'SH'
#!/bin/bash
set -eu
if [[ $1 = check ]]; then exit 0; fi
[[ $1 = nf ]]
step=${@: -2:1}
case $step in
  src/StepSyntax*.antt) echo '[]'; exit 0 ;;
  src/StepCrate_core.antt) count=$FIRST ;;
  src/StepCrate_mid.antt) count=$SECOND ;;
  src/StepCrate_app.antt) count=$THIRD ;;
  src/StepEnds.antt|src/StepGroupEnds0.antt)
    printf '%s ∷ ' $CUTS
    echo '[]'
    exit 0 ;;
  src/StepMir*.antt)
    sed -n 's/^value = translate_batch Seen_//p' "$step" >> dispatched
    echo '[]'
    exit 0 ;;
  src/StepBuiltIn.antt) touch complete; exit 17 ;;
  *) exit 19 ;;
esac
printf 'record {failures = []; count = %s' "$count"
if [[ $LABEL = nul && $step = src/StepCrate_mid.antt ]]; then printf '\000'; fi
echo '; own = λ x. empty; indexes = λ x. no_items}'
SH
chmod +x antt bin/head

failures=0
run() {
  local label=$1 dir=$work/$1 status=0 split=0
  if [[ $label = long ]]; then split=1; fi
  env -i LC_ALL=C PATH="$work/bin:$PATH" WORK="$dir" ANTT="$work/antt" JOBS=1 \
    RATTLE_BOOTSTRAP_SPLIT_MIR=$split LABEL="$label" FIRST="$2" SECOND="$3" THIRD="$4" CUTS="$5" \
    timeout -k 2 15 bash reference/stage0/stage0.sh --unproved crates program > "$label.log" 2>&1 || status=$?
  if [[ $status = 0 || ( $status -ge 124 && $status != 255 ) || -e program ||
        ! -s $dir/Ends || ( $label = read-error && ! -e $dir/injected ) ]]; then
    echo "Unexpected $label run (exit $status)" >&2
    cat "$label.log" >&2
    exit 1
  fi
  if [[ $# = 6 ]]; then
    if [[ -e $dir/complete ]] &&
       printf '%s\n' "core 0 $3" "mid $3 $4" "app $4 $6" | cmp -s - "$dir/dispatched"; then
      return
    fi
    echo "$label did not translate the expected ranges" >&2
  elif [[ ! -e $dir/dispatched ]] && ! compgen -G "$dir/src/StepMir*.antt" > /dev/null; then
    return
  else
    echo "$label reached MIR dispatch" >&2
  fi
  ((failures += 1))
}

run valid 0 7 13 '0 7 13 20' 20
# Distinct starts beyond both machine integers and a 200-byte header prefix.
printf -v stem '1%0178d' 0
run long 0 "${stem}2" "${stem}3" "${stem}2 ${stem}3 ${stem}4" "${stem}4"
run missing 0 7 13 '20'
run missing-mid 0 7 13 '13 20'
run first-nonzero 1 7 13 '1 7 13 20'
run duplicate-zero 0 0 13 '13 20'
run duplicate 0 7 7 '7 20'
run reversed 0 13 7 '7 13 20'
run terminal 0 7 20 '7 20'
run malformed 0 7x 13 '7 13 20'
run nul 0 7 13 '7 13 20'
run leading-zero 0 07 13 '7 13 20'
run read-error 0 7 13 '7 13 20'
((failures == 0))
echo 'Stage 0 crate start checks passed.'
