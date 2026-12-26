# SPDX-License-Identifier: Apache-2.0
# Both entry points check the option before removing a previous build.
case ${RATTLE_BOOTSTRAP_SPLIT_MIR-0} in
  0|1) ;;
  *) echo 'error: RATTLE_BOOTSTRAP_SPLIT_MIR must be 0 or 1' >&2; return 2 ;;
esac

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

# grouped_ends LIMIT CRATE... computes the same cuts as batch_ends
# on disjoint runs of complete crates. Concatenate inside AnTT so the normal
# form consumed by the translation loop has exactly the usual representation.
grouped_ends() {
  local limit=$1 crate final group every joined= parts=()
  shift
  if (($# == 0)); then echo 'error: expected at least one crate' >&2; return 2; fi
  { cat "$imports"; echo "from RattleStage0 use group_ends"; } > group.imports
  local imports=$PWD/group.imports
  while (($#)); do
    local members=("${@:1:8}")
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
