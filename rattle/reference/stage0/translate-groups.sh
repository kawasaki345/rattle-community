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
  translate_batches Together "$@"
}

translate_batches() {
  local prefix=$1
  shift
  local calls=("$@") pairs=
  local group=$prefix$1 crate=$3 i first last id raw terms= cached= starts=() ends=()
  while (($#)); do
    [[ $3 == "$crate" ]] || return 1
    starts+=("$1")
    ends+=("$2")
    if [[ -e Mir$1 ]]; then cached=1; fi
    terms+="translate_batch Seen_$crate $1 $2 ∷ "
    shift 3
  done
  if [[ ${RATTLE_BOOTSTRAP_MIR_RETRY-single} == pairs ]] && ((${#starts[@]} == 4)); then
    pairs=1
    # A parallel attempt can publish only the first half. Retry the
    # missing half as a pair, even after a non-memory error. A group
    # file means we were publishing a successful four-way result.
    if [[ -n $cached && ! -e $group ]]; then
      translate_pairs "${calls[@]}"
      return
    fi
  fi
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
      if ! process_memory_refusal "$status" "$group.log"; then
        cat "$group.log" >&2
        exit 255
      fi
      rm -f "$group.out"
      # Parallel workers send stderr to errors. Report every new retry on
      # the same pipe as progress, without counting it as a completed batch.
      if [[ -n $pairs ]]; then
        printf 'pairs %s\n' "$group" >&3
        translate_pairs "${calls[@]}"
        return
      fi
      printf 'retry %s\n' "$group" >&3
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
# Two triples per child. Only groups of four can call this function.
translate_pairs() {
  translate_batches TogetherPair "${@:1:6}"
  translate_batches TogetherPair "${@:7:6}"
}
export -f translate_group translate_batches translate_pairs
