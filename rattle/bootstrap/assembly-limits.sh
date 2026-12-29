# SPDX-License-Identifier: Apache-2.0
# The layout loop must consume an item on every nonempty iteration.
# Validate before using BATCH in shell arithmetic or passing limits to awk.
check_assembly_limit() {
  local value=$2 minimum=${3:-1} LC_ALL=C
  if [[ ! $value =~ ^[1-9][0-9]{0,18}$ ]] ||
     [[ ${#value} == 19 && $value > 9223372036854775807 ]] || ((value < minimum)); then
    echo "error: $1 must be an integer from $minimum to 9223372036854775807 without leading zeros" >&2
    return 2
  fi
}

check_assembly_limit BATCH "${BATCH:-300}"
check_assembly_limit BATCH_BYTES "${BATCH_BYTES:-300000}"
if [[ -v RATTLE_BOOTSTRAP_SURVEY_BATCH ]]; then
  check_assembly_limit RATTLE_BOOTSTRAP_SURVEY_BATCH "$RATTLE_BOOTSTRAP_SURVEY_BATCH" 40
fi
case ${RATTLE_BOOTSTRAP_PIECE_GROUP-1} in
  1|2|4|auto) ;;
  *) echo "error: RATTLE_BOOTSTRAP_PIECE_GROUP must be 1, 2, 4, auto or unset" >&2; exit 2 ;;
esac
