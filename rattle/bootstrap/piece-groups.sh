# SPDX-License-Identifier: Apache-2.0
# The normal form of a group is a list of the original optional word lists.
# Only an outer cons follows a closing parenthesis or an empty piece.
unpack_pieces() {
  local first=$1 count=$2 group=PieceGroup$1 index
  sed -e 's/) ∷ /)\n/g' -e 's/some \[\] ∷ /some []\n/g' "$group" > "$group.rows" || return 1
  [[ $(wc -l < "$group.rows") == $((count + 1)) ]] || return 1
  tail -n 1 "$group.rows" | cmp - <(printf '[]\n') || return 1
  # Match complete rows before reading them into the executable. A plain
  # grep for digits would lose a none, an empty piece or a missing boundary.
  head -n -1 "$group.rows" | grep -aEx 'some (\[\]|\(((0|[1-9][0-9]*) ∷ )+\[\]\))' > "$group.valid" || return 1
  [[ $(wc -l < "$group.valid") == "$count" ]] || return 1
  # Require the original single-line representation, including its final LF.
  { sed 's/$/ ∷ /' "$group.valid" | tr -d '\n' && printf '[]\n'; } | cmp - "$group" || return 1
  for ((index = 0; index < count; index++)); do
    sed -n "$((index + 1))p" "$group.valid" > "Piece$((first + index))" || return 1
  done
  rm -f "$group" "$group.rows" "$group.valid"
}

# Serial groups share one process budget. The normalizer still evaluates
# piece 0, including its completeness check, and every subsequent index.
piece_groups() {
  piece_group_range 0 "$1" "$2" "${JOB_MEMORY:-4}GiB"
}

piece_terms() {
  local index
  for ((index = $1; index < $2; index++)); do
    printf 'piece Whole Statics Layout %d ∷ ' "$index"
  done
  echo '[]'
}

# Rattle Community: a retained comparison can start at a later group.
# The production assembler always requests the entire half-open range.
piece_group_range() {
  local first=$1 total=$2 width=$3 allowance=$4 start index end group status retry=0
  if [[ $width == auto ]]; then width=4; retry=1; fi
  for ((start = first; start < total; start = end)); do
    end=$((total - start < width ? total : start + width))
    group=PieceGroup$start
    if ((retry)); then
      # Only the current checker can authorize a retry. Keep definition,
      # registration and output validation outside its status handler.
      piece_terms "$start" "$end" | define "Step$group" 'List (Option (List ℕ))' Whole Statics Layout
      status=0
      room="$allowance" run_nf "$group" || status=$?
      if ((status)); then
        if ! process_memory_refusal "$status" "$group.log"; then
          cat "$group.log" >&2
          exit 255
        fi
        rm -f "$group.out"
        echo "assembly: $group reached the process memory limit, retrying individual pieces" >&2
        # each can increase the budget. Use the original scalar evaluator
        # once per index, serially and under the same process allowance.
        for ((index = start; index < end; index++)); do
          room="$allowance" piece "$index"
        done
        continue
      fi
      check_evaluation "$group.out"
      mv "$group.out" "$group"
    else
      piece_terms "$start" "$end" |
        room="$allowance" evaluate "$group" 'List (Option (List ℕ))' Whole Statics Layout
    fi
    unpack_pieces "$start" "$((end - start))" || {
      echo "error: invalid pieces from $start to $((end - 1))" >&2
      return 1
    }
  done
}
