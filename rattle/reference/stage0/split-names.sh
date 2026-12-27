# SPDX-License-Identifier: Apache-2.0
# Every projection normalizes the same expression. Preserve failures
# in each projection and reconstruct in AnTT.

check_named_module() {
  "$ANTT" check --step-limit 400000000000 --memory-limit 256GiB ${room:+--process-memory "$room"} \
    "src/$1.antt" > "$1.check.log" 2>&1 || { cat "$1.check.log" >&2; return 1; }
}

split_named() {
  local name=$1 side part projection term prefix count= rendered
  local sides=(Left Right) parts=() suffix=table join=join_table
  local symbols='left_table, right_table, join_table'
  local header='^record \{failures = \[\]; count = (0|[1-9][0-9]*); own = '
  shift
  term=$(cat)
  if [[ $split_names == 4 && $name == Imported_* && ${#crates[@]} -gt 0 ]]; then
    sides=(Header First Second Third Fourth)
    suffix=part join=join_parts
    symbols='named_header, first_part, second_part, third_part, fourth_part, join_parts'
  fi
  { cat "$imports"; echo "from RattleStage0.Split use $symbols"; } > split.imports
  local imports=split.imports
  for side in "${sides[@]}"; do
    part=$side$name
    parts+=("$part")
    if [[ $side == Header ]]; then projection=named_header; else projection=${side,,}_$suffix; fi
    printf '%s (%s)\n' "$projection" "$term" | evaluate "$part" Named "$@"
    # A count is the first id of this crate. The later batch planner reads
    # it from the left result, so reject ambiguity before joining.
    # Leave room for any decimal ID that fits a Linux StepMir filename.
    prefix=$(named_prefix 512 "$part")
    if [[ ! $prefix =~ $header ]]; then
      echo "error: invalid Named result in $part" >&2
      return 1
    fi
    if [[ -n $count && $count != "${BASH_REMATCH[1]}" ]]; then
      echo "error: inconsistent counts for $name" >&2
      return 1
    fi
    count=${BASH_REMATCH[1]}
    # Finish rendering before publishing. Regenerate the module and its
    # registration even on retry, using the validated raw result.
    rendered=$part.rendered
    sed 's/ {s = [^{}]*}//g' "$part" | with_strings > "$rendered"
    define "$part" Named < "$rendered"
    rm -f "$rendered"
    check_named_module "$part"
  done
  echo "$join ${parts[*]}" | define "$name" Named "${parts[@]}"
  check_named_module "$name"
}
