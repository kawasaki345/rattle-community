#!/bin/bash
# Copyright 2026 Anthropic PBC
# SPDX-License-Identifier: Apache-2.0
# Rattle Community extracted the Stage 1 worker for use in reference tests.

check_antt_mib() {
  if [[ ! $2 =~ ^[1-9][0-9]{0,5}$ ]]; then
    echo "error: $1 must be an integer from 1 to 999999 without leading zeros" >&2
    return 2
  fi
}

# run_antt_worker LIMIT CHECKER ARGS...: keep the smaller process allowance
# and use a single worker inside each checker. An empty CHECKER selects the
# bootstrap executable on PATH, bypassing any shell function named antt.
run_antt_worker() {
  local limit=$1 checker=$2
  shift 2
  local args=("$@") i mib
  if [[ -n $limit ]]; then
    # modules.sh supplies a process size for parallel nf jobs. Keep a
    # smaller size, but cap the larger retries and cover serial calls too.
    for ((i = 0; i < ${#args[@]}; i++)); do
      [[ ${args[i]} = --process-memory ]] || continue
      if [[ ! ${args[i+1]-} =~ ^([1-9][0-9]{0,9})(MiB|GiB)$ ]]; then
        echo "error: invalid AnTT process size in bootstrap job" >&2
        return 2
      fi
      mib=${BASH_REMATCH[1]}
      if [[ ${BASH_REMATCH[2]} = GiB ]]; then mib=$((mib * 1024)); fi
      if ((mib > limit)); then args[i+1]=${limit}MiB; fi
      break
    done
    if ((i == ${#args[@]})); then args+=(--process-memory "${limit}MiB"); fi
  fi
  if [[ -n $checker ]]; then
    # Do not pass the wrapper back to a checker that consults ANTT.
    unset RATTLE_REFERENCE_CHECKER
    ANTT=$checker "$checker" "${args[@]}" -j 1
  else
    command antt "${args[@]}" -j 1
  fi
}

# An external TIME command in modules.sh must be able to launch the
# reference wrapper, including from xargs jobs in the work directory.
if [[ ${BASH_SOURCE[0]} == "$0" ]]; then
  set -euo pipefail
  check_antt_mib RATTLE_REFERENCE_ANTT_MIB "${RATTLE_REFERENCE_ANTT_MIB-}"
  run_antt_worker "$RATTLE_REFERENCE_ANTT_MIB" "${RATTLE_REFERENCE_CHECKER:?}" "$@"
fi
