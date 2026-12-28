#!/bin/bash
# SPDX-License-Identifier: Apache-2.0
# Check the reference transcriber and parse its output without a Stage 0 build.
set -euo pipefail
here=$(dirname "$(realpath -e "$0")")
root=$(realpath -e "${RATTLE_ROOT:-$here/../rattle}")
antt=${ANTT:-$root/build/cargo/release/antt}
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
mkdir "$work/src"
ln -s "$root/reference" "$work/reference"
cat > "$work/antt-project.json" <<'JSON'
{
  "name": "Probe",
  "mounts": {
    "RattleReference": "reference",
    "Rattle.syntax.specs": "reference/mounts/syntax",
    "Rattle.syntax.types": "reference/mounts/syntax_types"
  },
  "native-extensions": ["nat", "char", "string"]
}
JSON

for fixture in reference_receivers reference_expr2021 reference_ident reference_rule_arrow reference_rounds reference_statements; do
  echo "Checking $fixture" >&2
  export ANTT_CACHE_DIR="$work/$fixture-cache"
  cp "$here/$fixture.antt" "$work/src/Lib.antt"
  "$antt" check -j 1 "$work/src/Lib.antt"
  "$antt" nf -j 1 --whole "$work/src/Lib.antt" value > "$work/result"
  diff -u <(printf 'RattleReference.Prelude.true\n') "$work/result"
done
