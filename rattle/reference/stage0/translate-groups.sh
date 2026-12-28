# SPDX-License-Identifier: Apache-2.0
# Each xargs line contains complete start/end/crate triples. A cache hit
# terminates a run, as does changing the Seen module.
translation_groups() {
  local width=$1 call first last crate previous= pending=()
  for call in "${translations[@]}"; do
    read -r first last crate <<< "$call"
    if [[ $crate != "$previous" || -e Mir$first ]] || ((${#pending[@]} == width)); then
      if ((${#pending[@]})); then echo "${pending[*]}"; pending=(); fi
    fi
    if [[ -e Mir$first ]]; then
      echo "$call"
    else
      pending+=("$call")
    fi
    previous=$crate
  done
  if ((${#pending[@]})); then echo "${pending[*]}"; fi
}

translate_group() {
  local group=Together$1 crate=$3 i first last id raw terms= cached= starts=() ends=()
  while (($#)); do
    [[ $3 == "$crate" ]] || return 1
    starts+=("$1")
    ends+=("$2")
    if [[ -e Mir$1 ]]; then cached=1; fi
    terms+="translate_batch Seen_$crate $1 $2 ∷ "
    shift 3
  done
  # A previous attempt can have published a prefix. Reuse it through
  # the individual path and leave progress deduplication to report_mir.
  if [[ -z $cached ]] && ((${#starts[@]} > 1)); then
    # Never reuse a group result across plans, retries or changes of width.
    rm -f "$group"
    echo "${terms}[]" | define "Step$group" 'List Translated' "Seen_$crate"
    local status=0
    run_nf "$group" || status=$?
    if ((status)); then
      # Only the process memory monitor warrants dropping the grouping.
      # Keep this worker's limit and never consume its partial output.
      if ((status != 3)) || ! grep -E '^antt: out of room: this process holds [0-9]+ MiB of memory, over its limit of [0-9]+ MiB \(--process-memory SIZE;' "$group.log" > /dev/null; then
        cat "$group.log" >&2
        exit 255
      fi
      rm -f "$group.out"
      echo "MIR: $group reached the process memory limit, retrying individual batches" >&2
      for i in "${!starts[@]}"; do translate "${starts[i]}" "${ends[i]}" "$crate"; done
      return
    fi
    check_evaluation "$group.out"
    mv "$group.out" "$group"
    python3 -I -B "$translated" "${#starts[@]}" < "$group" > "$group.rows"
    for i in "${!starts[@]}"; do
      first=${starts[i]} last=${ends[i]} raw=Mir${starts[i]}
      sed -n "$((i + 1))p" "$group.rows" > "$raw.out"
      check_evaluation "$raw.out"
      echo "translate_batch Seen_$crate $first $last" | define "Step$raw" Translated "Seen_$crate"
    done
    for id in "${starts[@]}"; do mv "Mir$id.out" "Mir$id"; done
    rm -f "$group" "$group.rows"
  fi
  for i in "${!starts[@]}"; do translate "${starts[i]}" "${ends[i]}" "$crate"; done
}
export -f translate_group
