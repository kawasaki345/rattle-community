#!/bin/bash
# Copyright 2026 Anthropic PBC
# SPDX-License-Identifier: Apache-2.0

# Builds the compiler, as build/rattle.
#
#   Stage 0 is antt, which Cargo builds.
#   Stage 1 is a slow compiler with no prover, which antt builds with the reference and a proved backend.
#   Stage 2 is the whole compiler, which stage 1 builds.
#   Stage 3 is a dev build of the same, which stage 2 builds. It is fast enough to run O3.
#   Stage 4 is the same at O3, which stage 3 builds. A checked-in profile guides it; nothing is measured.
#   Stage 5 is that again, which stage 4 builds. The two have to be equal, byte for byte.
#
# Given a compiler, as in `./bootstrap.sh build/rattle`, it has that build stage 1, which is much faster.
# That compiler is then trusted, and no stage has a theorem.

set -euo pipefail

# Rattle Community: resolve the caller's path before changing directories.
given=
if (( $# > 1 )) || [[ $# == 1 && -z ${1-} ]]; then
  echo "Usage: $0 [compiler]" >&2
  exit 2
fi
if (( $# )); then
  # A command substitution would strip newlines from the end of the path.
  if ! IFS= read -r -d '' given < <(realpath -ez -- "$1"); then
    echo "error: supplied compiler path could not be resolved" >&2
    exit 2
  fi
fi
cd "$(dirname "$0")"
source bootstrap/steps.sh

# Modified by Rattle Community to validate settings and build inputs before cleanup.
if [[ -v RATTLE_BOOTSTRAP_LIGHT_ANTT && $RATTLE_BOOTSTRAP_LIGHT_ANTT != 1 ]]; then
  echo "error: RATTLE_BOOTSTRAP_LIGHT_ANTT must be 1 or unset" >&2
  exit 2
fi
if [[ -v RATTLE_BOOTSTRAP_TRIM_IMAGE && $RATTLE_BOOTSTRAP_TRIM_IMAGE != 1 ]]; then
  echo "error: RATTLE_BOOTSTRAP_TRIM_IMAGE must be 1 or unset" >&2
  exit 2
fi
if [[ -v RATTLE_BOOTSTRAP_SPLIT_ELAB && $RATTLE_BOOTSTRAP_SPLIT_ELAB != 1 ]]; then
  echo "error: RATTLE_BOOTSTRAP_SPLIT_ELAB must be 1 or unset" >&2
  exit 2
fi
prepare_jobs
if [[ -z $given ]]; then source bootstrap/assembly-limits.sh; fi
if [[ -v RATTLE_BOOTSTRAP_SPLIT_MIR || -v RATTLE_BOOTSTRAP_SPLIT_NAMES ||
      ( -z $given && ( -v RATTLE_BOOTSTRAP_MIR_GROUP || -v RATTLE_BOOTSTRAP_MIR_RETRY ) ) ]]; then
  source reference/stage0/group-ends.sh
  check_split_names reference/stage0
  if [[ -z $given ]]; then check_mir_group reference/stage0; fi
fi
crates compiler/cli/bootstrap > /dev/null
crates compiler/cli/rattle > /dev/null
require_facade
require_image_sources

# Stage 0 and the initial cleanup can both remove the input to Stage 1.
if [[ -n $given ]]; then
  if [[ ! -f $given || ! -s $given || ! -x $given ]]; then
    echo "error: supplied compiler must be a nonempty executable file" >&2
    exit 2
  fi
  IFS= read -r -d '' build_root < <(realpath -mz -- build)
  for output in stage{1..5} {call-table,mounts,x86-model}{,.new} \
      cargo/standalone/{Cargo.toml,Cargo.lock,crates,kernels,tools,allocator} \
      cargo/antt/Cargo.lock cargo/{release,"$musl"/release}/antt; do
    if [[ $given/ == "${build_root%/}/$output/"* ]]; then
      echo "error: supplied compiler would be lost when replacing build/$output" >&2
      exit 2
    fi
  done
  # generate_sources redirects into existing files and follows their links.
  for output in build/compiler/{backend/abi/tables/listings,proving/logic-hashes,cli/source-hash}/src/lib.rt; do
    if [[ $given -ef $output ]]; then
      echo "error: supplied compiler would be overwritten by $output" >&2
      exit 2
    fi
  done
fi

rm -rf build/stage{1..5}
[ "$given" ] || rm -f build/rattle
mkdir -p build/stage{1..5}

# antt trusts its cache, and two builds that share one overwrite each other's modules.
export ANTT_CACHE_DIR=$PWD/build/stage1/antt-cache

echo "Stage 0"
# Reuse the given-compiler settings on request for this standalone build only.
if [[ -n $given || -v RATTLE_BOOTSTRAP_LIGHT_ANTT ]]; then
  build_antt --config profile.release.lto=false --config profile.release.codegen-units=16
else
  build_antt
fi
generate_sources
bootstrap/mounts/generate.sh

echo "Stage 1"
if [ "$given" ]; then
  compile "$given" build/stage1 compiler/cli/bootstrap
  link "$given" build/stage1 bootstrap
else
  compile_with_antt build/stage1/bootstrap
fi

echo "Stage 2"
compile_with_prover build/stage1/bootstrap build/stage2
# Reduce retained memory in jemalloc-based rustc processes. build_image
# clears the caller's environment, so set this through Cargo just for it.
if [[ -v RATTLE_BOOTSTRAP_TRIM_IMAGE ]]; then
  cargo_jobs+=(--config "env.MALLOC_CONF='narenas:1,dirty_decay_ms:0,muzzy_decay_ms:0'")
fi
# Split code generation for the elaborator while keeping fat LTO on the image.
if [[ -v RATTLE_BOOTSTRAP_SPLIT_ELAB ]]; then
  cargo_jobs+=(--config profile.release.package.antt-elab.codegen-units=16)
fi
build_image
link build/stage1/bootstrap build/stage2 rattle --image $image

echo "Stage 3"
optimize build/stage2/rattle build/stage3
link build/stage2/rattle build/stage3 rattle --image $image

for stage in 4 5; do
  echo "Stage $stage"
  optimize build/stage$((stage - 1))/rattle build/stage$stage -O3 --profile compiler/cli/rattle/profile.txt
  link build/stage$((stage - 1))/rattle build/stage$stage rattle --image $image
done

diff --recursive --brief build/stage4 build/stage5
install build/stage5/rattle build/rattle
echo "Stages 4 and 5 are equal. The compiler is build/rattle, and no theorem covers it."
sha256sum build/rattle
