#!/bin/bash
# SPDX-License-Identifier: Apache-2.0
# Exercise the reference driver's omission checks without a real compiler.
set -euo pipefail
unset RATTLE_BOOTSTRAP_MIR_GROUP RATTLE_BOOTSTRAP_MIR_RETRY RATTLE_BOOTSTRAP_SPLIT_NAMES
export LC_ALL=C
root=$(realpath "${RATTLE_ROOT:-$(dirname "$0")/../rattle}")
work=$(mktemp -d --tmpdir="$(realpath "${TMPDIR:-/tmp}")")
trap 'rm -rf -- "$work"' EXIT
cd "$work"
unset RATTLE_BOOTSTRAP_SPLIT_MIR TIME room JOB_MEMORY BATCH BATCH_BYTES RATTLE_BOOTSTRAP_PIECE_GROUP
mkdir -p reference/{mounts,stage0} bootstrap/mounts core tools
cp "$root"/reference/stage0/{stage0.sh,group-ends.sh} reference/stage0/
cp "$root"/bootstrap/{modules.sh,assembly-limits.sh} bootstrap/
touch reference/antt-project.json core/lib.rt
echo 'use Rattle.body.specs.Types' > reference/stage0/imports
ln -s /bin/true reference/mounts/generate.sh
ln -s /bin/true bootstrap/mounts/generate.sh
echo 'core core/lib.rt' > crates

cat > bootstrap/assemble.sh <<'SH'
#!/bin/bash
set -eu
echo program > "$1"
first='function_item (callee 11 C.no_args)'
last='function_item (callee 22 (C.next_arg (C.array_of (C.scalar (M.int M.u8)) 3) C.no_args))'
case $ROWS in
  no) : > stubs; exit 0 ;;
  prefix) printf '%s\n%s' "$first" "$last" > stubs; exit 0 ;;
  generic) first='function_item (callee 18446744073709551617 (C.next_arg (C.scalar M.bool) (C.next_arg (C.a_const 7) C.no_args)))' ;;
  first) first=$EMIT ;;
  last) last=$EMIT ;;
esac
printf '%s\n' "$first" "$last" > stubs
SH
cat > antt <<'SH'
#!/bin/bash
set -eu
if [[ $1 = check ]]; then exit 0; fi
[[ $1 = nf ]]
case ${*: -2:1} in
  src/StepCrate_core.antt) echo 'record {failures = []; count = 0;}' ;;
  src/StepEnds.antt) echo '(20 ∷ [])' ;;
  src/StepMir0.antt)
    if [[ $ROWS = yes ]]; then
      echo 'record {skipped = (0, 65 ∷ [], "blocked") ∷ (1, 65 ∷ [], "blocked") ∷ [];}'
    else
      echo '[]'
    fi ;;
  src/StepMain.antt) echo 17 ;;
  src/StepUncompiled.antt)
    # Return only paths for the stub IDs actually passed to paths_of.
    touch evaluated
    if [[ $ROWS = generic ]]; then echo '(66 ∷ []) ∷ (67 ∷ []) ∷ []'; exit 0; fi
    if [[ $ROWS = paths ]]; then printf '%s\n' "$EMIT"; exit 0; fi
    for pair in '11 66' '22 67'; do
      if grep -q "${pair% *} ∷" src/StepUncompiled.antt; then
        printf '(%s ∷ []) ∷ ' "${pair#* }"
      fi
    done
    echo '[]' ;;
  *) echo '[]' ;;
esac
SH

# A failed process can still produce a complete stream, a prefix or no data.
export REAL_CAT REAL_AWK REAL_SORT
REAL_CAT=$(command -v cat)
cat > tools/cat <<'SH'
#!/bin/bash
set -eu
if [[ $FAULT = Main && $# = 1 && $1 = Main ]]; then
  touch injected
  case $EMIT in
    data) "$REAL_CAT" Main ;;
    prefix) head -c 1 Main ;;
    empty) ;;
  esac
  exit 17
fi
exec "$REAL_CAT" "$@"
SH
REAL_AWK=$(command -v awk)
REAL_SORT=$(command -v sort)
cat > tools/awk <<'SH'
#!/bin/bash
set -eu
if [[ $FAULT = stubs && ${!#} = stubs ]]; then
  touch injected
  if [[ $EMIT = data ]]; then echo 11; fi
  exit 17
fi
exec "$REAL_AWK" "$@"
SH
cat > tools/sort <<'SH'
#!/bin/bash
set -eu
if (( $# )); then
  file=${!#}
  if [[ ${file##*/} = "$FAULT" ]]; then
    touch injected
    if [[ $EMIT = data ]]; then "$REAL_SORT" "$@"; fi
    exit 17
  fi
fi
exec "$REAL_SORT" "$@"
SH
chmod +x tools/{cat,awk,sort} antt bootstrap/assemble.sh

failures=0
run() {
  local label=$1 expect=$2 fault=${3:-none} emit=${4-data} rows=${5:-yes}
  local dir=$work/$label status=0 skipped=$work/allowed.skips uncompiled=$work/allowed.uncompiled
  mkdir "$dir"
  printf 'A: blocked\nA: blocked\n' > "$skipped"
  printf 'C\nB\n' > "$uncompiled"
  case "$label" in
    optional) skipped= uncompiled= ;;
    duplicate) echo 'A: blocked' > "$skipped" ;;
    missing) echo B > "$uncompiled" ;;
    empty-lists|empty-with-rows) : > "$skipped"; : > "$uncompiled" ;;
  esac
  # A malformed byte must fail independently of the allowed path comparison.
  if [[ $label = *-byte ]]; then uncompiled=; fi
  if [[ $label = multibyte ]]; then printf '\303\251\n' >> "$uncompiled"; fi
  echo stale > app
  PATH=$work/tools:$PATH ANTT=$work/antt JOBS=1 WORK=$dir ROWS=$rows FAULT=$fault EMIT=$emit \
    SKIPPED=$skipped UNCOMPILED=$uncompiled \
    bash reference/stage0/stage0.sh --unproved crates app > "$dir/log" 2>&1 || status=$?
  if [[ $fault != none && ! -e $dir/injected ]]; then
    echo "$label did not reach the requested fault" >&2
    cat "$dir/log" >&2
    exit 1
  fi
  case $rows in
    first|last|prefix) [[ -s $dir/stubs ]] ;;
    paths) [[ -e $dir/evaluated && -s $dir/Uncompiled ]] ;;
  esac
  if [[ $expect = pass ]]; then
    [[ $status = 0 && -f app && $(< app) = program && ! -e $dir/made ]] ||
      { cat "$dir/log" >&2; exit 1; }
  elif [[ $status = 0 || -e app || -L app || ( $fault = stubs && -e $dir/evaluated ) ||
          ( ( $rows = first || $rows = last || $rows = prefix ) && ( -e $dir/evaluated || -e $dir/src/StepUncompiled.antt ) ) ||
          ( $fault = Main && ( -e $dir/src/Whole.antt || -e $dir/statics || -e $dir/made ||
                                -e $dir/stubs || -e $dir/evaluated || -e $dir/skipped.paths ) ) ]]; then
    local published=no evaluated=no
    if [[ -f app && $(< app) = program ]]; then published=yes; fi
    if [[ -e $dir/evaluated ]]; then evaluated=yes; fi
    echo "$label: exit=$status published=$published evaluated=$evaluated" >&2
    ((failures += 1))
  fi
}

run complete pass
printf 'A: blocked\nA: blocked\n' | cmp - complete/skipped.paths
printf 'B\nC\n' | cmp - complete/uncompiled
grep -Fq ' BuiltIn Definers 17 (λ id. Mir0)' complete/src/Whole.antt
for emit in data prefix empty; do
  run "entry-$emit" refuse Main "$emit"
done
run duplicate refuse
grep -Fxq 'error: allowed.skips lacks A: blocked' duplicate/log
run missing refuse
grep -Fxq 'error: allowed.uncompiled lacks C' missing/log
run optional pass
run empty-lists pass none data no
run empty-with-rows refuse
grep -Fxq 'error: allowed.skips lacks A: blocked' empty-with-rows/log
grep -Fxq 'error: allowed.uncompiled lacks B' empty-with-rows/log
for fault in stubs skipped.paths uncompiled allowed.skips allowed.uncompiled; do
  run "$fault-data" refuse "$fault" data
  # With no observed rows, comparison alone cannot detect losing the supplied list.
  rows=yes
  if [[ $fault = allowed.* ]]; then rows=no; fi
  run "$fault-empty" refuse "$fault" empty "$rows"
done

run missing-lf refuse none data prefix
run leading-zero refuse none 'function_item (callee 01 C.no_args)' first
run bad-generic refuse none 'function_item (callee 33 (C.next_arg (C.scalar M.bool C.no_args))' last
run reclosed refuse none 'function_item (callee 11 (C.next_arg )))((( C.no_args))' first
run joined refuse none 'function_item (callee 11 (C.next_arg (C.scalar M.bool)))(callee 22 (C.next_arg (C.scalar M.bool) C.no_args))' first
run joined-full refuse none 'function_item (callee 11 (C.next_arg (C.scalar M.bool) C.no_args))(callee 22 (C.next_arg (C.scalar M.bool) C.no_args))' first
run nested-callee refuse none 'function_item (callee 11 (C.next_arg (callee 22 C.no_args) C.no_args))' first
for pos in first last; do
  run "invalid-id-$pos" refuse none 'function_item (callee x C.no_args)' "$pos"
  run "unclosed-$pos" refuse none 'function_item (callee 33 C.no_args' "$pos"
  run "blank-$pos" refuse none '' "$pos"
done

# Count repeated paths before deduplication. A generic argument is not another callee.
run generic pass none data generic
grep -Fxq 'value = paths_of Every (18446744073709551617 ∷ 22 ∷ [])' generic/src/StepUncompiled.antt
run repeated pass none $'((66 ∷ []) ∷\n (66 ∷ []) ∷ [])' paths
grep -Fxq 'value = paths_of Every (11 ∷ 22 ∷ [])' repeated/src/StepUncompiled.antt
printf 'B\n' | cmp - repeated/uncompiled
run multibyte pass none '(195 ∷ 169 ∷ []) ∷ (67 ∷ []) ∷ []' paths
printf 'C\n\303\251\n' | cmp - multibyte/uncompiled
run absent-paths refuse none '[]' paths
run one-path refuse none '(66 ∷ []) ∷ []' paths
run extra-path refuse none '(66 ∷ []) ∷ (67 ∷ []) ∷ (66 ∷ []) ∷ []' paths
run empty-path refuse none '[] ∷ (67 ∷ []) ∷ []' paths
run truncated-list refuse none '(66 ∷ []) ∷ (67 ∷ []) ∷ ' paths
run oversized-byte refuse none '(66 ∷ []) ∷ (256 ∷ []) ∷ []' paths
run negative-byte refuse none '(66 ∷ []) ∷ (-1 ∷ []) ∷ []' paths
run nul-byte refuse none '(66 ∷ []) ∷ (67 ∷ 0 ∷ []) ∷ []' paths
run junk-list refuse none '(66 ∷ []) ∷ (67 ∷ []) ∷ [] tail' paths
run missing-cons refuse none '(66 []) ∷ (67 ∷ []) ∷ []' paths
run carriage-byte refuse none '(66 ∷ []) ∷ (67 ∷ 13 ∷ []) ∷ []' paths
run newline-byte refuse none '(66 ∷ []) ∷ (67 ∷ 10 ∷ []) ∷ []' paths
((failures == 0))
echo 'Reference omission checks passed.'
