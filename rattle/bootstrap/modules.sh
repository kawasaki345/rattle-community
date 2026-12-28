# Copyright 2026 Anthropic PBC
# SPDX-License-Identifier: Apache-2.0
# Modified by Rattle Community to validate results and share the bounded nf command.

# Steps that run antt, each in a process of its own. The folder is a project named Build, and each module
# begins with the file that `imports` names.

export LC_ALL=C ANTT=${ANTT:-antt} JOBS=${JOBS:-8}

# define NAME TYPE [MODULE...]: makes the term on the standard input the value of a module.
define() {
  local name=$1 type=$2
  shift 2
  { cat "$imports"
    for module; do echo "from Build.$module use value as $module"; done
    printf 'abbrev pub value : %s\nvalue = ' "$type"; tr -d '\n'; echo
  } > "$name.new"
  mv "$name.new" "src/$name.antt"
  grep -qx "pub mod $name" src/Lib.antt || echo "pub mod $name" >> src/Lib.antt
}

# The empty list still prints as []. Only a successful scan without a
# failure record can publish a result or reuse one from an earlier run.
check_evaluation() {
  if [[ ! -f $1 || ! -s $1 ]]; then
    echo "error: missing or empty evaluation $1" >&2
    exit 255
  fi
  if grep -o '^record {failures = [^[][^;]*' "$1" >&2; then
    exit 255
  elif [[ $? != 1 ]]; then
    echo "error: could not scan evaluation $1" >&2
    exit 255
  fi
}

# Run just the checker so grouped translation can inspect its exit status.
# Publication still requires a successful call and check_evaluation.
run_nf() {
  ${TIME:-} "$ANTT" nf --whole --step-limit 400000000000 --memory-limit 256GiB \
    ${room:+--process-memory $room} "src/Step$1.antt" value > "$1.out" 2> "$1.log"
}

# evaluate NAME TYPE [MODULE...]: prints the value of the term on the standard input to NAME.
evaluate() {
  if [ -e "$1" ]; then
    cat > /dev/null
    check_evaluation "$1"
    return
  fi
  define "Step$1" "${@:2}"
  run_nf "$1" || { cat "$1.log" >&2; exit 255; }
  check_evaluation "$1.out"
  mv "$1.out" "$1"
}

# each FUNCTION: calls it on every line of the standard input. A call that fails is made again, by half
# as many jobs with twice the memory, and at last alone.
each() {
  local jobs=$JOBS gibibytes=${JOB_MEMORY:-4}
  cat > calls
  for (( ; jobs > 1; jobs /= 2, gibibytes *= 2)); do
    room=${gibibytes}GiB xargs -a calls -P $jobs -I {} \
      bash -c "bash -euo pipefail -c '$1 {}' 2>> errors || echo '{}'" > again
    mv again calls
  done
  xargs -a calls -I {} bash -euo pipefail -c "$1 {}"
}

list() { for term; do printf '%s ∷ ' "$term"; done; echo '[]'; }

export -f define check_evaluation run_nf evaluate
