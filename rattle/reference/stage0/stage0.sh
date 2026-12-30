#!/bin/bash
# Copyright 2026 Anthropic PBC
# SPDX-License-Identifier: Apache-2.0
# Modified by Rattle Community for per-job checks, complete syntax batches, input, crate boundary and omission checks, name splitting and import rounds, grouped planning and module recovery.

# stage0.sh --unproved CRATES OUTPUT: compiles crates to an executable, with nothing but antt.
#
# Each line of the file CRATES has a crate's name, its root file and the earlier crates that it uses.
# The first is core, and the last has main. antt reads no files, and frees no memory while it
# evaluates. So each step is a process, which prints a module for later ones.
# A run goes on from where the last one with the same WORK stopped.

set -euo pipefail
shopt -s inherit_errexit

if [ "${1:-}" != --unproved ]; then
  echo "error: no contract is proved of the MIR, so the first argument has to be --unproved" >&2
  exit 2
fi
shift

here=$(dirname "$(realpath "$0")") manifest=$(realpath "$1") output=$(realpath "$2")
source "$here/group-ends.sh"
check_mir_group "$here"
check_split_names "$here"
split_names=${RATTLE_BOOTSTRAP_SPLIT_NAMES:-0}
if [[ $split_names != 0 ]]; then source "$here/split-names.sh"; fi
automatic_names=0
use_rounds=0
fixed_names=0
case $split_names in
  auto) automatic_names=1 ;;
  rounds|rounds4) automatic_names=1; use_rounds=1 ;;
  fixed-rounds|fixed-quarters|fixed-six|fixed-ten) use_rounds=1; fixed_names=1 ;;
esac
# The first large crate can start with the same step in modes 1 and 4.
# Mark mode 4 before evaluating anything. Older workspaces have no marker.
incompatible_names() {
  echo 'error: use a fresh WORK when changing RATTLE_BOOTSTRAP_SPLIT_NAMES' >&2
  exit 2
}
if [[ -n ${WORK:-} ]]; then
  if [[ -e $WORK/split-names-4 || -L $WORK/split-names-4 ]]; then
    [[ $split_names == 4 && -d $WORK/split-names-4 && ! -L $WORK/split-names-4 ]] || incompatible_names
  fi
  # The separate witness catches loss of the decision directory, including
  # when only the finish was split and the import looks like mode 0.
  for mode in auto rounds rounds4 fixed-rounds fixed-quarters fixed-six fixed-ten; do
    marker=split-names-$mode
    if [[ -e $WORK/$marker || -L $WORK/$marker || -e $WORK/src/.$marker || -L $WORK/src/.$marker ]]; then
      [[ $split_names == "$mode" && -d $WORK/$marker && ! -L $WORK/$marker &&
         -d $WORK/src/.$marker && ! -L $WORK/src/.$marker ]] || incompatible_names
    fi
  done
  if ((fixed_names)); then
    # The fixed layouts require a fresh project to start without the
    # marker pair. None accepts a per-crate decision.
    if [[ -d $WORK/split-names-$split_names ]]; then
      for file in "$WORK/split-names-$split_names/"{Imported,Crate}_*; do
        [[ ! -e $file && ! -L $file ]] || incompatible_names
      done
      # Whole imports are never part of a fixed layout. Whole finishes
      # are valid for small crates only. A matching import or projection
      # identifies a large crate even after an interrupted join.
      for file in "$WORK/"{Imported,Crate}_* "$WORK/src/"StepCrate_*.antt; do
        [[ -e $file || -L $file ]] || continue
        name=${file##*/}
        if [[ $name == StepCrate_*.antt ]]; then
          name=${name#Step}
          name=${name%.antt}
        elif [[ $name == *.* ]]; then
          continue  # Diagnostic logs and partial output are not raw results.
        fi
        [[ $name == Crate_* ]] || incompatible_names
        crate=${name#Crate_}
        for part in "$WORK/src/Imported_$crate.antt" \
            "$WORK/"{,Step}{{Head,Tail}{First,Third,LeftFourth},{Left,Right}Second}Imported_"$crate"{,.new} \
            "$WORK/src/"{,Step}{{Head,Tail}{First,Third,LeftFourth},{Left,Right}Second}Imported_"$crate.antt" \
            "$WORK/"{Header,First,Second,Third,Fourth,LeftFourth,RightFourth,Left,Right}{Imported,Crate}_"$crate" \
            "$WORK/src/"{,Step}{Header,First,Second,Third,Fourth,LeftFourth,RightFourth,Left,Right}{Imported,Crate}_"$crate.antt"; do
          [[ ! -e $part && ! -L $part ]] || incompatible_names
        done
      done
    else
      # Raw names and projections can survive even if src was lost.
      # split_named would otherwise reuse them without evaluating a step.
      for file in "$WORK/src/"*.antt "$WORK/"{Imported,Crate}_* "$WORK/"Round[0-9]*_* \
          "$WORK/"{Header,First,Second,Third,Fourth,LeftFourth,RightFourth,Left,Right}{Imported,Crate}_* \
          "$WORK/"{Ends,GroupEnds[0-9]*,Mir[0-9]*}; do
        [[ ! -e $file && ! -L $file ]] || incompatible_names
      done
    fi
  fi
  # The two finer layouts share RightFourth. LeftFourth is a leaf in
  # fixed-six and a join in fixed-ten. Neither splits a finish further.
  for file in "$WORK/"{,src/}*{Imported,Crate}_*; do
    [[ -e $file || -L $file ]] || continue
    name=${file##*/}
    [[ ${name#Step} =~ ^([a-zA-Z]*)(Imported|Crate)_ ]] || continue
    side=${BASH_REMATCH[1]} kind=${BASH_REMATCH[2]}
    case $side in
      HeadFirst|TailFirst|LeftSecond|RightSecond|HeadThird|TailThird|HeadLeftFourth|TailLeftFourth)
        [[ $split_names == fixed-ten ]] || incompatible_names ;;
      LeftFourth|RightFourth)
        [[ $split_names == fixed-six || $split_names == fixed-ten ]] || incompatible_names ;;
      ''|Header|First|Second|Third|Fourth)
        [[ $kind == Imported && ( $split_names == fixed-ten ||
           $split_names == fixed-six && $side == Fourth ) ]] || continue ;;
      *) continue ;;
    esac
    [[ $kind == Imported && -d $WORK/split-names-$split_names && -f $file && ! -L $file ]] ||
      incompatible_names
    # Joins are rewritten and checked on restart. Only the rendered module,
    # define's temporary file and a prior check log can survive, never a
    # normalization step or its raw result.
    case $split_names:$side in
      fixed-six:Fourth|fixed-ten:|fixed-ten:First|fixed-ten:Second|fixed-ten:Third|fixed-ten:LeftFourth|fixed-ten:Fourth)
        [[ $name != Step* && ( $file == "$WORK/src/"*.antt ||
           $file == "$WORK/$name" && ( $name == *.new || $name == *.check.log ) ) ]] || incompatible_names ;;
    esac
  done
  # These layouts never produce half tables, even for the first import.
  if [[ $split_names == fixed-quarters || $split_names == fixed-six || $split_names == fixed-ten ]]; then
    for file in "$WORK/"{,src/}{Left,Right}{Imported,Crate}_*; do
      [[ ! -e $file && ! -L $file ]] || incompatible_names
    done
  else
    for file in "$WORK/"{,src/}{Header,First,Second,Third,Fourth}Crate_*; do
      [[ ! -e $file && ! -L $file ]] || incompatible_names
    done
  fi
  for step_file in "$WORK/src/"{Step,}Round[0-9]*_*.antt; do
    [[ -e $step_file || -L $step_file ]] || continue
    [[ $use_rounds == 1 && -d $WORK/split-names-$split_names ]] || incompatible_names
  done
  # Whole import steps remain after an automatic fallback. A bare
  # StepCrate can also belong to a small crate in any mode.
  for step_file in "$WORK"/src/StepImported_*.antt; do
    [[ -e $step_file || -L $step_file ]] || continue
    [[ $split_names == 0 || ( $automatic_names == 1 && -d $WORK/split-names-$split_names ) ]] ||
      incompatible_names
  done
  # A finish can split independently. Check every surviving projection
  # before touching the previous output, even if both markers disappeared.
  for step_file in "$WORK/src/Step"{Left,Right,Header,First,Second,Third,Fourth,LeftFourth,RightFourth}{Imported,Crate}_*.antt; do
    [[ -e $step_file || -L $step_file ]] || continue
    [[ ${step_file##*/} =~ ^Step([a-zA-Z]+)((Imported|Crate)_.+)\.antt$ ]] || incompatible_names
    side=${BASH_REMATCH[1]} result=${BASH_REMATCH[2]}
    if ((automatic_names)); then
      decision=$WORK/split-names-$split_names/$result
      [[ -d $decision && ! -L $decision ]] || incompatible_names
    elif ((fixed_names)); then
      [[ -d $WORK/split-names-$split_names ]] || incompatible_names
    elif [[ $split_names != 1 && ! -d $WORK/split-names-4 ]]; then
      incompatible_names
    fi
    if [[ $split_names == fixed-quarters || $split_names == fixed-six || $split_names == fixed-ten ]]; then
      [[ $side != Left && $side != Right ]] || incompatible_names
    elif [[ $side == Left || $side == Right ]]; then
      [[ $result == Crate_* || ( $split_names != rounds4 && $split_names != fixed-rounds ) ]] || incompatible_names
    else
      [[ $result == Imported_* && $split_names != 1 ]] || incompatible_names
    fi
  done
fi
source "$here/../../bootstrap/assembly-limits.sh"
for list in ${SKIPPED:-} ${UNCOMPILED:-}; do [ -f "$list" ] || { echo "error: there is no file $list" >&2; exit 2; }; done
"$here/../mounts/generate.sh" --check
"$here/../../bootstrap/mounts/generate.sh"
# Fail before touching the output or writing project files if setup fails.
if [[ -z ${WORK:-} ]]; then WORK=$(mktemp -d); fi
mkdir -p -- "$WORK/src"
WORK=$(realpath -e -- "$WORK")
cd "$WORK"
# A subsequent registration would run into the interrupted line.
if [[ -s src/Lib.antt ]] && ! tail -c 1 src/Lib.antt | grep -qx ''; then
  echo 'error: incomplete src/Lib.antt. Use a fresh WORK directory.' >&2
  exit 1
fi
if [[ $split_names == 4 && ! -d split-names-4 ]]; then mkdir split-names-4; fi
if ((automatic_names || use_rounds)) && [[ ! -d split-names-$split_names ]]; then
  mkdir "split-names-$split_names" "src/.split-names-$split_names"
fi
# Older drivers parsed four-digit batches but omitted them when naming
# a crate. Never reuse their later results, even after a full syntax retry.
for wide in Syntax1000_*.list; do
  [[ -e $wide || -L $wide ]] || continue
  if [[ ! -d .syntax-wide || -L .syntax-wide ]]; then
    echo 'error: use a fresh WORK for crates with more than 900 syntax batches' >&2
    exit 2
  fi
done
rm -f "$output"

sed "s|: \"\\([.m]\\)|: \"$here/../\\1|; s|\"RattleReference\"|\"Build\"|
  s|\"mounts\": {|& \"RattleReference\": \"$here/..\", \"RattleStage0\": \"$here\",\
 \"RattleMini\": \"$here/../../bootstrap/backend\", \"RattleMiniProof\": \"$here/../../bootstrap/proof\",\
 $(for it in link linux object; do printf '"Rattle.%s": "%s",' $it "$here/../../build/mounts/$it"; done)|" "$here/../antt-project.json" > antt-project.json
touch src/Lib.antt
export imports=$here/imports
source "$here/../../bootstrap/modules.sh"

# The backend's proof comes first, so that a broken one doesn't wait for the front end.
"$ANTT" check --step-limit 400000000000 --memory-limit 256GiB "$here/../../bootstrap/proof/src/Theorem.antt" > proof.log 2>&1 ||
  { cat proof.log >&2; exit 1; }

# Writes "104 ∷ 105 ∷" as 'text "hi" ++', which antt checks and loads several times faster.
with_strings() {
  awk 'function flush() { if (run != "") printf "text \"%s\" ++ ", run; run = "" }
    BEGIN {
      RS = " "
      for (code = 32; code < 127; code++) spelled[code] = sprintf("%c", code)
      spelled[10] = "\\n"; spelled[34] = "\\\""; spelled[92] = "\\\\"
    }
    held != "" && $0 == "∷" { run = run spelled[held]; held = ""; last = $0; next }
    held != "" { flush(); printf "%s ", held; held = "" }
    {
      word = $0
      starts = sub(/^\(+/, "", word)
      if (word in spelled && (starts || last == "∷" || last == "=")) {
        if (starts) { flush(); printf "%s", substr($0, 1, length($0) - length(word)) }
        held = word
      } else { flush(); printf "%s ", $0 }
      last = $0
    }'
}

# step NAME TYPE [MODULE...]: evaluates a term once, for later steps to use.
step() {
  evaluate "$@"
  if [[ -e src/$1.antt || -L src/$1.antt ]]; then
    if [[ ! -f src/$1.antt || -L src/$1.antt ]]; then
      echo "error: expected a regular module file for $1. Use a fresh WORK directory." >&2
      return 1
    fi
    # plan_translations already checked and registered the retained MIR.
    if [[ $2 == Translated ]]; then return 0; fi
    # A stop between define's rename and its index append can leave a
    # source without a registration. Render again from the checked raw
    # result in that case.
    local count status=0
    count=$(grep -Fxc "pub mod $1" src/Lib.antt) || status=$?
    if [[ $status:$count == 0:1 && -s src/$1.antt ]]; then
      return 0
    fi
    if [[ $status:$count != 1:0 || ! -s src/Lib.antt ]]; then
      echo "error: invalid cached module or registration for $1. Use a fresh WORK directory." >&2
      return 1
    fi
  fi
  # A failed producer can still feed a prefix to define. Finish rendering
  # before publishing a module that the next retry would reuse.
  if [[ $2 =~ ^(Parsed|Part|Named)$ ]]; then
    sed 's/ {s = [^{}]*}//g' "$1" | with_strings
  else
    sed 's/ {s = [^{}]*}//g' "$1"
  fi > "$1.rendered"
  define "$1" "$2" < "$1.rendered"
  rm -f "$1.rendered"
}

bytes() {
  local rows
  rows=$(od -An -v -tu1 -w64 | sed -E 's/ +/, /g; s/^,(.*)/[\1 ],/') || return 1
  echo "joined [ $rows ]"
}

texts() { for word; do printf 'text "%s" ∷ ' "$word"; done; echo '[]'; }

# pieces NAME ROOT: lists a crate's files, each with its module's path. A huge line is cut between constants.
pieces() {
  local root file count=0
  root=$(cd "$(dirname "$manifest")" && realpath -e --no-symlinks "$2")
  find "${root%/*}" -name '*.rt' -printf '%P\n' | sort | while read -r file; do
    [ "$file" = "${root##*/}" ] && module= || module=${file%.rt}
    awk -v stem="pieces/$1.$((count += 1))." -v module="${module//\// }" '
      function start() { close(out); out = stem (++n); printf "" > out; print out, module }
      BEGIN { start() }
      {
        while (length($0) > 40000 && (at = index($0, "; pub const "))) {
          print substr($0, 1, at) > out
          start()
          $0 = substr($0, at + 2)
        }
        print > out
      }' "${root%/*}/$file"
  done
}

# Syntax, in batches of a crate's files.
mkdir -p pieces
declare -A syntax_for
while read -r name root _ || [ "$name" ]; do
  # Record the exact names in creation order. A glob with a fixed width
  # drops Syntax1000, and a wildcard can mix core with extra_core.
  syntax_for[$name]=$(
    batch=100 size=0
    : > "Syntax${batch}_$name.list"
    echo "Syntax${batch}_$name"
    pieces "$name" "$root" | while read -r piece module; do
      if ((size >= 30000)); then
        batch=$((batch + 1)) size=0
        if ((batch == 1000)); then mkdir -p .syntax-wide; fi
        : > "Syntax${batch}_$name.list"
        echo "Syntax${batch}_$name"
      fi
      size=$((size + $(wc -c < "$piece")))
      echo "$piece $module" >> "Syntax${batch}_$name.list"
    done
  )
done < "$manifest"

parse() {
  local sources piece module path data
  # A worker can retry only if the whole batch fails before step caches
  # the result. Check each substitution even in shells without inherit_errexit.
  sources=$(while read -r piece module; do
    path=$(texts $module) || exit 1
    data=$(bytes < "$piece") || exit 1
    echo "($path, $data)," || exit 1
  done < "$1.list") || return 1
  echo "parse_pieces [ $sources ]" | step "$1" Parsed
  "$ANTT" check --step-limit 400000000000 ${room:+--process-memory "$room"} "src/$1.antt" > "$1.log" 2>&1 || { cat "$1.log" >&2; exit 255; }
}
export -f with_strings step bytes texts parse
echo "syntax: $(ls Syntax*.list | wc -l) batches" >&2
ls Syntax*.list | sed 's/\.list$//' | each parse

# Names, a crate at a time.
declare -A named_results
limits="(record { max_type_depth = ${MAX_TYPE_DEPTH:-DEFAULT_TYPE_DEPTH} })"
effort="(record { search_depth = ${SEARCH_DEPTH:-DEFAULT_SEARCH_DEPTH};
  max_macro_depth = ${MAX_MACRO_DEPTH:-DEFAULT_MACRO_DEPTH} })"
every='(λ _. no_item)' items="(no_items $limits $effort)" crates=()
while read -r name root dependencies || [ "$name" ]; do
  echo "names: $name" >&2
  syntax=${syntax_for[$name]} parts=
  crate="$items (record { name = text \"$name\"; dependencies = $(texts $dependencies); files = [] })
    (files_of ($(list $syntax)))"

  # Expanding all of a crate's own macros in one process may take too much memory.
  # Read every piece. A failed scan must not silently select an unsplit job.
  if grep -c macro_rules! "pieces/$name".* > /dev/null; then
    for ((part = 1; ; part++)); do
      echo "read_part 600 $crate ($(list $parts))" | step "Part${part}_$name" Part $syntax $parts "${crates[@]}"
      parts+=" Part${part}_$name"
      if grep -c '^record {failures = \[\]; unread = none' "Part${part}_$name" > /dev/null; then
        break
      elif [[ $? != 1 ]]; then
        exit 1
      fi
    done
  elif [[ $? != 1 ]]; then
    exit 1
  fi
  # Keep pipefail's status separate from the arithmetic comparison.
  size=$(cat "pieces/$name".* | wc -c)
  named_results[$name]=Crate_$name
  if ((size < 400000)); then
    if [[ $split_names == fixed-ten ]] && ((${#crates[@]})); then
      small_named "$name" "$items" "$crate ($(list $parts))" $syntax $parts < /dev/null
    else
      echo "name_crate $crate ($(list $parts))" | step "Crate_$name" Named $syntax $parts "${crates[@]}"
    fi
  elif [[ $split_names != 0 ]]; then
    if ((use_rounds && ${#crates[@]})); then
      rounds_import "$name" "$crate ($(list $parts))" $syntax $parts < /dev/null
    else
      echo "import_crate $crate ($(list $parts))" | build_named "Imported_$name" $syntax $parts "${crates[@]}"
    fi
    echo "finish_crate $items Imported_$name" | build_named "Crate_$name" "Imported_$name" "${crates[@]}"
    if [[ $split_names == fixed-quarters || $split_names == fixed-six || $split_names == fixed-ten ]]; then
      named_results[$name]=HeaderCrate_$name
    elif (( ! automatic_names )) || [[ -d split-names-$split_names/Crate_$name ]]; then
      named_results[$name]=LeftCrate_$name
    fi
  else
    echo "import_crate $crate ($(list $parts))" | step "Imported_$name" Named $syntax $parts "${crates[@]}"
    echo "finish_crate $items Imported_$name" | step "Crate_$name" Named "Imported_$name" "${crates[@]}"
  fi

  crates+=("Crate_$name")
  every="(then_named $every Crate_$name)" items="(items_of $every Crate_$name)"
done < "$manifest"
echo "$items" | define Every Items "${crates[@]}"

# MIR, in batches of items.
translate() {
  echo "translate_batch Seen_$3 $1 $2" | step "Mir$1" Translated "Seen_$3" 3>&- >&2
  printf '%s %s\n' "$1" "$3" >&3
}
export -f step translate

# Only successful calls send a crate name, including calls that reused a
# previous result. Workers can finish out of order across several rounds.
report_mir() {
  local start=$SECONDS count=0 total=${#translations[@]} id crate last=
  local -A seen=()
  while read -r id crate; do
    if [[ $id == pairs ]]; then
      [[ $crate =~ ^Together(0|[1-9][0-9]*)$ ]] || return 1
      echo "MIR: $crate reached the process memory limit, retrying in pairs" >&2
      continue
    fi
    if [[ $id == retry ]]; then
      [[ $crate =~ ^Together(Pair)?(0|[1-9][0-9]*)$ ]] || return 1
      echo "MIR: $crate reached the process memory limit, retrying individual batches" >&2
      continue
    fi
    [[ ! ${seen[$id]+yes} ]] || continue
    seen[$id]=1
    count=$((count + 1))
    last=$crate
    if ((count < total && (count == 1 || count % 100 == 0))); then
      echo "MIR progress: $count/$total $crate $((SECONDS - start))s" >&2
    fi
  done
  echo "$count $last $((SECONDS - start))"
}

if [[ ${RATTLE_BOOTSTRAP_SPLIT_MIR:-} = 1 ]]; then
  grouped_ends "${SOURCE_BYTES:-6000}" "${crates[@]}"
else
  echo "batch_ends ${SOURCE_BYTES:-6000} Every" | evaluate Ends 'List ℕ' Every
fi
read_batch_cuts
echo "MIR: $((${#cuts[@]} - 1)) batches" >&2

# A process pays for each module that it imports, so a batch gets only the crates below its own.
declare -A below starts
read_crate_starts "${crates[@]}"
while read -r name root dependencies || [ "$name" ]; do
  wanted=" ${crates[0]} Crate_$name $(for it in $dependencies; do echo -n "${below[$it]} "; done)"
  every='(λ _. no_item)' below[$name]=
  for crate in "${crates[@]}"; do
    if [[ $wanted = *" $crate "* ]]; then every="(then_named $every $crate)" below[$name]+=" $crate"; fi
  done
  echo "items_of $every Crate_$name" | define "Seen_$name" Items ${below[$name]}
done < "$manifest"

plan_translations
# Keep progress on fd 3 separate from each's retry list. Only announce
# completion after the entire pipeline succeeds, including the last retry.
if [[ ${RATTLE_BOOTSTRAP_MIR_GROUP-1} == 1 ]]; then
  progress=$(printf '%s\n' "${translations[@]}" | each translate 3>&1 >&2 | report_mir)
else
  source "$here/translate-groups.sh"
  export translated=$here/translated.py
  progress=$(translation_groups "$RATTLE_BOOTSTRAP_MIR_GROUP" | each translate_group 3>&1 >&2 | report_mir)
fi
read -r completed last elapsed <<< "$progress"
if ((completed != ${#translations[@]})); then
  echo "error: incomplete MIR translation progress" >&2
  exit 1
fi
# A worker can fail after renaming a result but before appending its
# registration. A retry sees the rendered file and skips define. Reconcile
# the index in one pass after the last worker has exited.
mir_ids=("${translations[@]%% *}")
register_cached_mir "${mir_ids[@]/#/StepMir}" "${mir_ids[@]/#/Mir}"
echo "MIR progress: $completed/$completed $last ${elapsed}s" >&2

# Each line has a skipped item's id, its path and the reason.
{ grep -ho 'skipped = [^[][^;]*' src/Mir*.antt || [ $? = 1 ]; } | sed -E 's/\(([0-9]+),/\n\1/g' | awk '
  $1 ~ /^[0-9]+$/ {
    path = ""
    for (i = 2; $i != "[]," && i < NF; i += 2) path = path sprintf("%c", $i + 0)
    print "skipped", $1, path ":", (split($0, quoted, "\"") > 1 ? quoted[2] : "out of fuel")
  }' | tee skipped >&2

# search LOW HIGH: a binary search for the batch that has the item `id`.
search() {
  local middle=$((($1 + $2) / 2))
  if (($1 == middle)); then printf 'Mir%s' "${cuts[middle]}"; return; fi
  printf '(elim (id < %s) [ true ↦ ' "${cuts[middle]}" &&
  search "$1" "$middle" &&
  printf ' | false ↦ ' &&
  search "$middle" "$2" &&
  printf ' ])'
}
echo "built_in_traits Every" | step BuiltIn 'List (List ℕ × ℕ)' Every
echo "definers Every" | step Definers 'List (ℕ × ℕ)' Every
echo "main_id Every" | evaluate Main ℕ Every
# A read error can leave a prefix that is itself a valid entry id.
main=$(cat Main)
# One expansion can exceed the environment's limit for a single string.
unset lookup
lookup=$(search 0 $((${#cuts[@]} - 1)))
echo "program_of $limits BuiltIn Definers $main (λ id. $lookup)" |
  define Whole Source BuiltIn Definers $(printf 'Mir%s ' "${cuts[@]:0:${#cuts[@]}-1}")

# The program has every static, even one that only uncompiled code names. The backend wants their ids out of order.
{ grep -oh 'of_static record {id = [0-9]*' src/Mir*.antt || [ $? = 1 ]; } |
  awk '{ print NR * 7919 % 10007, $NF }' | sort -n | cut -d' ' -f2 > statics

"$here/../../bootstrap/assemble.sh" made

# The functions that weren't compiled. One whose MIR faults would leave the theorem with nothing to say.
# Project exactly one callee id per line. Preserve large nested ids as text.
stub_count=$(wc -l < stubs)
stub_ids=$(awk '
  !/^function_item \(callee (0|[1-9][0-9]*) (C\.no_args|\(C\.next_arg .+ C\.no_args\)+)\)$/ { exit 1 }
  {
    # The generic arguments may themselves contain types and argument lists.
    if ($0 ~ /callee.*callee/) exit 1
    brackets = $0
    gsub(/[^()]/, "", brackets)
    depth = 0
    for (i = 1; i <= length(brackets); i++) {
      depth += (substr(brackets, i, 1) == "(" ? 1 : -1)
      if (depth <= 0 && i < length(brackets)) exit 1
    }
    if (depth != 0) exit 1
    print $3
  }' stubs) || { echo 'error: cannot read stub callees' >&2; exit 1; }
ids=()
if [[ -n $stub_ids ]]; then mapfile -t ids <<< "$stub_ids"; fi
if ((${#ids[@]} != stub_count)); then
  echo 'error: incomplete stub list' >&2
  exit 1
fi
stub_list=$(list "${ids[@]}")
rm -f Uncompiled
echo "paths_of Every ($stub_list)" | evaluate Uncompiled 'List (List ℕ)' Every

# paths_of maps each id to one byte list. Count before sort -u because
# distinct instantiations or closures can share the same printed path.
awk -v count="$stub_count" '
  function require(ok) {
    if (!ok) { print "error: invalid Uncompiled path list" > "/dev/stderr"; exit 1 }
  }
  { gsub(/[()]/, " & "); for (j = 1; j <= NF; j++) word[++n] = $j }
  END {
    i = 1
    wrapped = word[1] == "(" && (word[2] == "(" || word[2] == "[]")
    if (wrapped) i++
    for (row = 0; row < count; row++) {
      require(word[i++] == "(")
      path = ""
      while (word[i] != "[]") {
        byte = word[i++]
        require(byte ~ /^[1-9][0-9]*$/ && byte + 0 <= 255 && byte != 10 && byte != 13)
        require(word[i++] == "∷")
        path = path sprintf("%c", byte)
      }
      i++
      require(path != "" && word[i++] == ")" && word[i++] == "∷")
      print path
    }
    require(word[i++] == "[]")
    if (wrapped) require(word[i++] == ")")
    require(i == n + 1)
  }' Uncompiled | sort -u > uncompiled
sed 's/^/not compiled: /' uncompiled >&2

# unlisted LIST FILE: the lines of FILE that LIST lacks, or has less often.
# Process substitutions hide sort failures. Check the allowed list first,
# then let pipefail report errors while reading the actual omissions.
unlisted() (
  [ -n "$1" ] || exit 0
  sorted=$(mktemp) || exit 1
  trap 'rm -f -- "$sorted"' EXIT
  sort -- "$1" > "$sorted" || exit 1
  sort -- "$2" | comm -13 "$sorted" - | sed "s|^|error: ${1##*/} lacks |"
)
# A function whose body is refused changes no look-up, and one that is needed is missing or uncompiled.
cut -d' ' -f3- skipped | awk '/: its header is refused$/ || !/::_*[a-z][A-Za-z0-9_]*: /' > skipped.paths
missing=$(unlisted "${SKIPPED:-}" skipped.paths && unlisted "${UNCOMPILED:-}" uncompiled) || exit 1
[ -z "$missing" ] || { echo "$missing" >&2; exit 1; }
mv made "$output"
