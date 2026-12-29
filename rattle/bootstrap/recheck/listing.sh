#!/bin/bash
# Copyright 2026 Anthropic PBC
# SPDX-License-Identifier: Apache-2.0
# Modified by Rattle Community to validate the manifest and Stage 0 settings before cleanup.

# listing.sh OUTPUT: builds compiler/cli/listing as ../../bootstrap.sh builds stage 1, with only antt.
# Run it after that script, which builds antt and writes the generated crates.

set -euo pipefail
shopt -s inherit_errexit
output=$(realpath -m "$1")
cd "$(dirname "$0")/../.."
source bootstrap/steps.sh

manifest=$(reference_manifest compiler/cli/listing)
# Stage 0 checks these again when it starts, after the old work is gone.
source reference/stage0/group-ends.sh
check_mir_group reference/stage0
check_split_names reference/stage0
source bootstrap/assembly-limits.sh
workers=$(reference_workers)
rm -rf build/without-antt "$output".{work,cache}
export ANTT_CACHE_DIR=$output.cache
bootstrap/recheck/without-antt.sh build/without-antt
sed "s|/compiler/antt/src/|/build/without-antt/|" <<< "$manifest" > "$output.crates"

JOBS=$workers WORK=$output.work SKIPPED=$PWD/bootstrap/skipped UNCOMPILED=$PWD/bootstrap/uncompiled \
  reference/stage0/stage0.sh --unproved "$output.crates" "$output"
