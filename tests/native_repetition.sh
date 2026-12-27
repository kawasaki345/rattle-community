#!/bin/bash
# SPDX-License-Identifier: Apache-2.0
# Check missing matcher repetition operators and the shared transcriber in both dialects.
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

command = sys.argv[2:]
missing = "expected `*`, `+` or `?` after a macro repetition"
malformed = "these rules are malformed, or have an unsupported fragment"
total = failed = 0


def check(name, marked, message=None, *, generated=False):
    global total, failed
    if message:
        # Mark the intended token even when two adjacent parentheses look alike.
        before, span, after = marked.split("@")
        source = before + span + after
        line = before.count("\n") + 1
        column = len(before.rsplit("\n", 1)[-1]) + 1
        text = source.splitlines()[line - 1]
        margin = " " * len(str(line))
        category = "parse" if message == missing else "other"
        projection = [{"version": "v1", "category": category, "line": line, "column": column}]
    else:
        source = marked
    for ext in ("rs", "rt"):
        total += 1
        file = Path(f"{name}.{ext}")
        file.write_bytes((source + "\n").encode())
        output = Path(f"{file}.object")
        result = subprocess.run([*command, "--output", output, file], capture_output=True)
        if message:
            expected = (f"error: {message}\n{margin}--> {file}:{line}:{column}\n"
                        f"{margin} |\n{line} | {text}\n{margin} | {' ' * (column - 1)}{'^' * len(span)}\n")
            if generated:
                expected += (f"note: in the macro call at {file}:2:1\n"
                             "  |\n2 | make!($);\n  | ^^^^^^^^^\n")
            expected += "\nfound 1 error\n"
            try:
                actual = normalize(result.stderr.decode())
            except ValueError as exc:
                actual = str(exc)
            if (result.returncode == 1 and not output.exists() and not output.is_symlink()
                    and result.stderr == expected.encode() and actual == projection):
                continue
            print(f"Expected {message!r} at {file}:{line}:{column}", file=sys.stderr)
            if actual != projection:
                print(f"Expected {projection}, got {actual}", file=sys.stderr)
        elif (result.returncode == 0 and output.is_file()
              and not output.is_symlink() and output.stat().st_size > 0):
            continue
        failed += 1
        print(f"Unexpected result for {file} (exit {result.returncode})", file=sys.stderr)
        print(result.stderr.decode(errors="replace"), file=sys.stderr)


check("plain", "macro_rules! pick { ($($x:expr@)@) => { 7u8 }; }", missing)
check("comma", "macro_rules! pick { [$($x:expr)@,@] => { 7u8 }; }", missing)
check("module", """mod direct {
    macro_rules! pick {
        (first) => { 3u8 };
        {/* 雪 */ $($x:expr@)@ /* end */} => { 7u8 };
    }
}""", missing)
check("nested", "macro_rules! pick { ($($($x:expr@)@),*) => { 7u8 }; }", missing)
check("nested_comma", "macro_rules! pick { ($($($x:expr)@,@);+) => { 7u8 }; }", missing)
check("bracket", "macro_rules! pick { ([ $($x:expr@)@ ]) => { 7u8 }; }", missing)

# Pass the dollar through a token tree so the generated matcher reaches the
# definition parser. Local and generated definitions keep the macro name.
for name, tail in (("plain", ""), ("comma", ",")):
    rule = "macro_rules! @pick@ { ($($x:expr)" + tail + ") => { 7u8 }; }"
    check("local_" + name, "fn probe() -> u8 { " + rule + " pick!(1) }", missing)
    check("generated_" + name, "macro_rules! make { ($d:tt) => { "
          "macro_rules! @pick@ { ($d($d x:expr)" + tail + ") => { 7u8 }; } }; }\nmake!($);",
          missing, generated=True)
    check("rhs_" + name, "macro_rules! pick { ($($x:expr),*) => { $($x)" + tail
          + " }; }\nfn probe() -> u8 { @pick!(1)@ }", malformed)

for name, tail in (("semi", ";"), ("word", "bad"), ("after_comma", ",bad"), ("group", "(x)")):
    check(name, "macro_rules! @pick@ { ($($x:expr)" + tail + ") => { 7u8 }; }", malformed)

for name, operator, args in (("star", "*", ""), ("plus", "+", "a b"), ("optional", "?", "a"),
                             ("list", ",*", "a, b"), ("separated", ";+", "a; b")):
    check(name, "macro_rules! pick { ($($x:ident)" + operator + ") => { 7u8 }; }\n"
          "fn probe() -> u8 { pick!(" + args + ") }")

if failed:
    sys.exit(f"{failed} of {total} macro repetition cases failed.")
print(f"All {total} macro repetition cases passed.")
PY
