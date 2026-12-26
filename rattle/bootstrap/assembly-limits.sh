# SPDX-License-Identifier: Apache-2.0
# The layout loop must consume an item on every nonempty iteration.
# Validate before using BATCH in shell arithmetic or passing limits to awk.
check_assembly_limit() {
  local value=$2 LC_ALL=C
  if [[ ! $value =~ ^[1-9][0-9]{0,18}$ ]] ||
     [[ ${#value} == 19 && $value > 9223372036854775807 ]]; then
    echo "error: $1 must be an integer from 1 to 9223372036854775807 without leading zeros" >&2
    return 2
  fi
}

check_assembly_limit BATCH "${BATCH:-300}"
check_assembly_limit BATCH_BYTES "${BATCH_BYTES:-300000}"
