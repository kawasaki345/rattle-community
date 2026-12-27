# SPDX-License-Identifier: Apache-2.0
# Sourced only for opt-in large crates. Both halves normalize the same
# expression. Keep failures on both sides and reconstruct in AnTT.

check_named_module() {
  "$ANTT" check --step-limit 400000000000 --memory-limit 256GiB ${room:+--process-memory "$room"} \
    "src/$1.antt" > "$1.check.log" 2>&1 || { cat "$1.check.log" >&2; return 1; }
}

split_named() {
  local name=$1 side half projection term prefix count= rendered
  local header='^record \{failures = \[\]; count = (0|[1-9][0-9]*); own = '
  shift
  term=$(cat)
  { cat "$imports"; echo 'from RattleStage0.Split use left_table, right_table, join_table'; } > split.imports
  local imports=split.imports
  for side in Left Right; do
    half=$side$name
    projection=${side,,}_table
    printf '%s (%s)\n' "$projection" "$term" | evaluate "$half" Named "$@"
    # A count is the first id of this crate. The later batch planner reads
    # it from the left result, so reject ambiguity before joining.
    prefix=$(head -c 200 "$half")
    if [[ ! $prefix =~ $header ]]; then
      echo "error: invalid Named result in $half" >&2
      return 1
    fi
    if [[ -n $count && $count != "${BASH_REMATCH[1]}" ]]; then
      echo "error: inconsistent counts for $name" >&2
      return 1
    fi
    count=${BASH_REMATCH[1]}
    # Finish rendering before publishing. Regenerate the module and its
    # registration even on retry, using the validated raw result.
    rendered=$half.rendered
    sed 's/ {s = [^{}]*}//g' "$half" | with_strings > "$rendered"
    define "$half" Named < "$rendered"
    rm -f "$rendered"
    check_named_module "$half"
  done
  echo "join_table Left$name Right$name" | define "$name" Named "Left$name" "Right$name"
  check_named_module "$name"
}
