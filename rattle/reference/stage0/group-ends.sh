# SPDX-License-Identifier: Apache-2.0
# Both entry points check the option before removing a previous build.
case ${RATTLE_BOOTSTRAP_SPLIT_MIR-0} in
  0|1) ;;
  *) echo 'error: RATTLE_BOOTSTRAP_SPLIT_MIR must be 0 or 1' >&2; return 2 ;;
esac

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
