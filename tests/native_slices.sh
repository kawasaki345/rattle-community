#!/bin/bash
# SPDX-License-Identifier: Apache-2.0
# Check slice diagnostics and their v1 locations against the installed compiler.
set -euo pipefail
export LC_ALL=C
repo=$(realpath -e "$(dirname "$0")/..")
root=$(realpath -e "${RATTLE_ROOT:-$repo/rattle}")
rattle=$(realpath -e "${RATTLE:-$root/build/rattle}")
stage=$(realpath -e "${RATTLE_STAGE:-$root/build/stage5}")
work=$(mktemp -d --tmpdir="$(realpath -e "${TMPDIR:-/tmp}")")
trap 'rm -rf -- "$work"' EXIT
cd "$work"

args=(object --baseline --crate-name app)
for crate in core std; do
  args+=(--interface "$stage/$crate.interface" --codegen-interface "$stage/$crate.codegen-interface")
done

python3 -IB -X utf8 - "$repo" "$rattle" "${args[@]}" <<'PY'
from pathlib import Path
import subprocess
import sys

sys.path.insert(0, sys.argv[1])
from integration.adapters.compiler_diagnostics import normalize

total = failed = 0


def check(name, source, span=None, message=None):
    global total, failed
    for ext in ("rs", "rt"):
        total += 1
        file = Path(f"{name}.{ext}")
        file.write_bytes((source + "\n").encode())
        output = Path(f"{file}.object")
        result = subprocess.run([*sys.argv[2:], "--output", output, file], capture_output=True, timeout=30)
        if span is None:
            if (result.returncode == 0 and not result.stderr and not output.is_symlink()
                    and output.is_file() and output.stat().st_size):
                continue
        else:
            # The renderer counts characters, including the comment before [a].
            column = source.index(span) + 1
            expected = (f"error: {message}\n --> {file}:1:{column}\n  |\n1 | {source}\n"
                        f"  | {' ' * (column - 1)}{'^' * len(span)}\n\nfound 1 error\n")
            projection = [{"version": "v1", "category": "type", "line": 1, "column": column}]
            if (result.returncode == 1 and not output.exists() and not output.is_symlink()
                    and result.stderr == expected.encode()):
                actual = normalize(result.stderr.decode())
                if actual == projection:
                    continue
                print(f"{file}: expected {projection}, got {actual}", file=sys.stderr)
        failed += 1
        print(f"Unexpected result for {file} (exit {result.returncode})", file=sys.stderr)
        print(result.stderr.decode(errors="replace"), file=sys.stderr)


check("scalar", "fn f(x: u8) { /* 雪 */ if let [a] = x {} }",
      "[a]", "`u8` isn't an array or a slice")
check("array", "fn f(x: [u8; 1]) { /* 雪 */ if let [a] = x {} }")
check("rest", "fn f(xs: &[u8]) { if let &[_, rest @ ..] = xs {} }",
      "rest @ ..", "a slice's elements can be matched one by one, or borrowed with `name @ ..`")
check("rest_ref", "fn f(xs: &[u8]) { if let &[_, ref rest @ ..] = xs {} }")
check("subslice", "fn f(xs: &[u8]) { let rest = xs[1..]; }",
      "xs[1..]", "this has no size, so it has to be borrowed")
check("subslice_ref", "fn f(xs: &[u8]) { let rest = &xs[1..]; }")

if failed:
    sys.exit(f"{failed} of {total} slice cases failed.")
print(f"All {total} slice cases passed.")
PY
