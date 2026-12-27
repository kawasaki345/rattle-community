#!/bin/bash
# Copyright 2026 Anthropic PBC
# SPDX-License-Identifier: Apache-2.0
# Modified by Rattle Community to check source inputs before invoking the compiler.

# mir.sh COMPILER FOLDER: prints the file of MIR that the compiler's step `mir` makes of that program.
# Leave THREADS at 1 for a compiler that antt built.

set -euo pipefail
shopt -s inherit_errexit
compiler=$(realpath "$1")
cd "$(dirname "$0")/../.."
source bootstrap/steps.sh

words=() folders=()
graph=$(crates "$2")
for crate in $graph; do
  entry=$(root "$crate")
  children=$(dependencies "$crate")
  word="$(name "$crate")=$entry"
  for below in $children; do word+=",$(name "$below")"; done
  words+=("$word")
  folders+=("${entry%/*}")
done
find "${folders[@]}" -name '*.rt' | tar c --format=ustar --dereference --hard-dereference -T - |
  ${RUN_UNDER:-} "$compiler" mir --threads "${THREADS:-1}" --library-crates core,os,access,heap,global,alloc,std "${words[@]}"
