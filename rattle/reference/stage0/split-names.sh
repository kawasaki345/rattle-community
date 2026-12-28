# SPDX-License-Identifier: Apache-2.0
# Every projection normalizes the same expression. Preserve failures
# in each projection and reconstruct in AnTT.

run_named_check() {
  "$ANTT" check --step-limit 400000000000 --memory-limit 256GiB ${room:+--process-memory "$room"} \
    "src/$1.antt" > "$1.check.log" 2>&1
}

check_named_module() {
  run_named_check "$1" || { cat "$1.check.log" >&2; return 1; }
}

# Materialize a whole record or a checked projection from its raw value.
render_named() {
  local name=$1
  sed 's/ {s = [^{}]*}//g' "$name" | with_strings > "$name.rendered"
  define "$name" Named < "$name.rendered"
  rm -f "$name.rendered"
}

publish_named() {
  render_named "$@"
  check_named_module "$1"
}

# The later planner reads this count as the first id of the crate.
named_count() {
  local prefix header='^record \{failures = \[\]; count = (0|[1-9][0-9]*); own = '
  prefix=$(named_prefix 512 "$1") || return 1
  if [[ ! $prefix =~ $header ]]; then
    echo "error: invalid Named result in $1" >&2
    return 1
  fi
  echo "${BASH_REMATCH[1]}"
}

# A failed full import and a failed finish are separate decisions. Lock in
# each split before producing any parts, including on an interrupted run.
auto_named() {
  local name=$1 decision=split-names-auto/$1 term status=0 file
  shift
  term=$(cat)
  if [[ -e $decision || -L $decision ]]; then
    [[ -d $decision && ! -L $decision && ! -e $name && ! -L $name ]] || incompatible_names
  else
    for file in src/Step{Left,Right,Header,First,Second,Third,Fourth}"$name.antt"; do
      [[ ! -e $file && ! -L $file ]] || incompatible_names
    done
    if [[ -e $name || -L $name ]]; then
      [[ -f $name && ! -L $name ]] || incompatible_names
      check_evaluation "$name"
      named_count "$name" > /dev/null
    else
      printf '%s\n' "$term" | define "Step$name" Named "$@"
      run_nf "$name" || status=$?
      if ((status == 0)); then
        check_evaluation "$name.out"
        named_count "$name.out" > /dev/null
        mv "$name.out" "$name"
      fi
    fi
    if ((status == 0)); then
      # Checking a large rendered record can cost more than normalization.
      # Keep rendering and registration outside the conditional checker call.
      render_named "$name"
      run_named_check "$name" || status=$?
      if ((status == 0)); then return 0; fi
      if ! process_memory_refusal "$status" "$name.check.log"; then
        cat "$name.check.log" >&2
        return 1
      fi
      # Retire the whole result before publishing the decision. An interruption
      # before the final rename can only retry the whole path. No projection
      # reads the unchecked record or overwrites its diagnostic.
      local saved
      saved=$(mktemp -d "$name.refused.XXXXXXXX")
      mv -T "$name" "$saved/whole"
      mv -T "$name.check.log" "$saved/check.log"
      mv -T "$saved" "$decision"
    else
      if ! process_memory_refusal "$status" "$name.log"; then
        cat "$name.log" >&2
        exit 255
      fi
      rm -f "$name.out"
      mkdir "$decision"
    fi
    echo "splitting $name after reaching the process memory limit" >&2
  fi
  split_names=4 split_named "$name" "$@" <<< "$term"
}

split_named() {
  local name=$1 side part projection term current raw count=
  local sides=(Left Right) parts=() suffix=table join=join_table
  local symbols='left_table, right_table, join_table'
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
    # Only a complete projection with the expected count may be reused.
    raw=$part
    if [[ ! -e $part ]]; then
      printf '%s (%s)\n' "$projection" "$term" | define "Step$part" Named "$@"
      run_nf "$part" || { cat "$part.log" >&2; exit 255; }
      raw=$part.out
    fi
    check_evaluation "$raw"
    current=$(named_count "$raw")
    if [[ -n $count && $count != "$current" ]]; then
      echo "error: inconsistent counts for $name" >&2
      return 1
    fi
    if [[ $raw != "$part" ]]; then mv "$raw" "$part"; fi
    count=$current
    publish_named "$part"
  done
  echo "$join ${parts[*]}" | define "$name" Named "${parts[@]}"
  check_named_module "$name"
}
