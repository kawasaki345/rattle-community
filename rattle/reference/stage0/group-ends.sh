# SPDX-License-Identifier: Apache-2.0
# Both entry points check the option before removing a previous build.
case ${RATTLE_BOOTSTRAP_SPLIT_MIR-0} in
  0|1) ;;
  *) echo 'error: RATTLE_BOOTSTRAP_SPLIT_MIR must be 0 or 1' >&2; return 2 ;;
esac

check_split_names() {
  case ${RATTLE_BOOTSTRAP_SPLIT_NAMES-0} in
    0) return 0 ;;
    1|4|auto|rounds|rounds4|fixed-rounds|fixed-quarters|fixed-six|fixed-ten)
      if [[ -f $1/split-names.sh && -s $1/split-names.sh && -r $1/split-names.sh ]]; then
        return 0
      fi
      echo 'error: RATTLE_BOOTSTRAP_SPLIT_NAMES needs split-names.sh' >&2 ;;
    *) echo 'error: RATTLE_BOOTSTRAP_SPLIT_NAMES must be 0, 1, 4, auto, rounds, rounds4, fixed-rounds, fixed-quarters, fixed-six or fixed-ten' >&2 ;;
  esac
  return 2
}

check_mir_group() {
  case ${RATTLE_BOOTSTRAP_MIR_RETRY-single} in
    single) ;;
    pairs)
      if [[ ${RATTLE_BOOTSTRAP_MIR_GROUP-1} != 4 ]]; then
        echo 'error: RATTLE_BOOTSTRAP_MIR_RETRY=pairs requires RATTLE_BOOTSTRAP_MIR_GROUP=4' >&2
        return 2
      fi ;;
    *)
      echo 'error: RATTLE_BOOTSTRAP_MIR_RETRY must be single, pairs or unset' >&2
      return 2 ;;
  esac
  case ${RATTLE_BOOTSTRAP_MIR_GROUP-1} in
    1) return 0 ;;
    2|4)
      if [[ -f $1/translate-groups.sh && -s $1/translate-groups.sh && -r $1/translate-groups.sh &&
            -f $1/translated.py && -s $1/translated.py && -r $1/translated.py ]] &&
         python3 -I -B -c 'import sys; sys.exit(sys.version_info < (3, 10))'; then
        return 0
      fi
      echo 'error: RATTLE_BOOTSTRAP_MIR_GROUP needs both grouping helpers and Python 3.10+' >&2 ;;
    *) echo 'error: RATTLE_BOOTSTRAP_MIR_GROUP must be 1, 2, 4 or unset' >&2 ;;
  esac
  return 2
}

# Both planners can emit 0 when the first item fills the budget. The
# translator caches by start id, so [0,0) would collide with the first job.
# Consume one optional leading zero and require increasing positive ends.
read_batch_cuts() {
  local ends
  ends=$(LC_ALL=C awk '
    {
      for (i = 1; i <= NF; i++) {
        word = $i
        if (!started) { wrapped = sub(/^\(/, "", word); started = 1 }
        if (done) exit 1
        if (separator) {
          if (word != "∷") exit 1
          separator = 0
        } else if (word == (wrapped ? "[])" : "[]")) {
          done = 1
        } else {
          if (word !~ /^(0|[1-9][0-9]*)$/) exit 1
          if (seen && (length(word) < length(last) ||
              (length(word) == length(last) && "x" word <= "x" last))) exit 1
          if (word != "0") printf "%s ", word
          last = word
          seen = separator = 1
        }
      }
    }
    END { if (!done || !seen || last == "0") exit 1 }
  ' Ends) || { echo "error: invalid MIR batch endpoints in Ends" >&2; return 1; }
  read -ra cuts <<< "0 $ends"
}

# Bash drops NUL bytes in command substitutions. Keep a damaged count
# distinguishable from a valid one. The caller checks the pipeline status.
named_prefix() {
  head -c "$1" "$2" | LC_ALL=C tr '\000' '?'
}

# Every crate root starts a new batch. Match in manifest order before
# assigning any ranges. Use strings for IDs, arithmetic only for positions.
read_crate_starts() {
  local module name prefix id cursor=0 last=$((${#cuts[@]} - 1))
  local header='^record \{failures = \[\]; count = (0|[1-9][0-9]*);'
  for module; do
    name=${module#Crate_}
    # The final endpoint has at least as many digits as any start.
    # Leave room for the header and the delimiter.
    prefix=$(named_prefix "$((64 + ${#cuts[-1]}))" "${named_results[$name]}") || return 1
    if [[ ! $prefix =~ $header ]]; then
      echo "error: invalid starting ID for $name" >&2
      return 1
    fi
    id=${BASH_REMATCH[1]}
    if ((cursor)); then
      while ((cursor < last)) && [[ ${cuts[cursor]} != "$id" ]]; do ((cursor += 1)); done
    fi
    if ((cursor >= last)) || [[ ${cuts[cursor]} != "$id" ]]; then
      echo "error: expected an ordered MIR batch start for $name at $id" >&2
      return 1
    fi
    starts[$id]=$name
    ((cursor += 1))
  done
}

# define publishes a module before appending its name. If the process
# stopped in between, step will reuse the file without calling define.
# Read the index once per pass, after checking cached inputs and again
# after dispatch when all the workers have stopped writing.
register_cached_mir() {
  local index=src/Lib.antt missing
  if [[ ! -f $index || ! -r $index ]] || ! tail -c 1 "$index" | grep -qx ''; then
    echo "error: missing or incomplete $index. Use a fresh WORK directory." >&2
    return 1
  fi
  missing=$(printf '%s\n' "$@" | LC_ALL=C awk '
    FILENAME != "-" {
      if ($0 !~ /^pub mod [^[:space:][:cntrl:]]+$/) {
        print "error: invalid generated module index " FILENAME > "/dev/stderr"
        exit 1
      }
      if ($3 ~ /^(Step)?Mir[0-9]+$/ && seen[$3]++) {
        print "error: cached " $3 " is registered twice in " FILENAME > "/dev/stderr"
        exit 1
      }
      next
    }
    NF && !seen[$0] { print "pub mod " $0 }
  ' "$index" -) || return 1
  [[ -z $missing ]] || printf '%s\n' "$missing" >> "$index"
}

# Check the whole plan before each can start a job. A raw evaluation may
# still need its module, but step would silently reuse an orphan module.
# Compare completed modules against their saved evaluations as well.
# WORK still requires unchanged inputs and a trusted cache.
plan_translations() {
  local i start end crate= raw module step header actual expected
  local -A planned=()
  local complete=()
  translations=()
  [[ -f $imports && -r $imports ]] || { echo "error: cannot read $imports" >&2; return 1; }
  if IFS= read -r -d '' header < "$imports"; then
    echo "error: unexpected NUL in $imports" >&2
    return 1
  fi
  for ((i = 1; i < ${#cuts[@]}; i++)); do
    start=${cuts[i - 1]} end=${cuts[i]}
    crate=${starts[$start]:-$crate}
    if [[ -z $crate ]]; then echo "error: no crate for Mir$start" >&2; return 1; fi
    raw=Mir$start module=src/Mir$start.antt step=src/StepMir$start.antt
    planned[$module]=1
    translations+=("$start $end $crate")
    if [[ -L $module ]]; then
      echo "error: cached $raw has a linked module. Use a fresh WORK directory." >&2
      return 1
    fi
    if [[ -e $raw || -e $module ]]; then
      printf -v expected '%sfrom Build.Seen_%s use value as Seen_%s\nabbrev pub value : Translated\nvalue = translate_batch Seen_%s %s %s\n' \
        "$header" "$crate" "$crate" "$crate" "$start" "$end"
      if [[ ! -f $raw || ! -s $raw || ! -f $step || ! -s $step || ! -r $step ||
            ( -e $module && ( ! -f $module || ! -s $module ) ) ]] ||
         IFS= read -r -d '' actual < "$step" || [[ $actual != "$expected" ]]; then
        echo "error: cached $raw has a different range, crate or incomplete files. Use a fresh WORK directory." >&2
        return 1
      fi
      # Mirror step and define for Translated. Stream large normal forms
      # through cmp instead of keeping a second module in shell variables.
      if [[ -e $module ]] && ! {
        printf '%sabbrev pub value : Translated\nvalue = ' "$header" &&
          sed 's/ {s = [^{}]*}//g' "$raw" | tr -d '\n' &&
          printf '\n'
      } | cmp -s - "$module"; then
        echo "error: cached $raw disagrees with $module or could not be read. Use a fresh WORK directory." >&2
        return 1
      fi
      if [[ -e $module ]]; then complete+=("$raw"); fi
    fi
  done
  # The skipped-item and static scans consume every matching module.
  for module in src/Mir*.antt; do
    [[ -e $module && ! ${planned[$module]+yes} ]] || continue
    raw=${module##*/}
    echo "error: cached ${raw%.antt} is outside the MIR plan. Use a fresh WORK directory." >&2
    return 1
  done
  register_cached_mir "${complete[@]}"
}

# grouped_ends LIMIT CRATE... computes the same cuts as batch_ends
# on disjoint runs of complete crates. Concatenate inside AnTT so the normal
# form consumed by the translation loop has exactly the usual representation.
grouped_ends() {
  grouped_ends_with_width 8 "$@"
}

# The replay harness can measure narrower groups on the same saved input.
grouped_ends_with_width() {
  local width=$1 limit=$2 crate final group every joined= parts=()
  [[ $width =~ ^[1248]$ ]] || { echo 'error: expected a group width of 1, 2, 4 or 8' >&2; return 2; }
  shift 2
  if (($# == 0)); then echo 'error: expected at least one crate' >&2; return 2; fi
  { cat "$imports"; echo "from RattleStage0 use group_ends"; } > group.imports
  local imports=$PWD/group.imports
  while (($#)); do
    local members=("${@:1:width}")
    shift "${#members[@]}"
    final=false
    if (($# == 0)); then final=true; fi
    every='(λ _. no_item)'
    for crate in "${members[@]}"; do every="(then_named $every $crate)"; done
    group=GroupEnds${#parts[@]}
    echo "group_ends $limit ${members[0]} $final (items_of $every ${members[-1]})" |
      evaluate "$group" 'List ℕ' "${members[@]}"
    define "$group" 'List ℕ' < "$group"
    parts+=("$group")
    joined+="$group ++ "
  done
  echo "${joined}[]" | evaluate Ends 'List ℕ' "${parts[@]}"
}
