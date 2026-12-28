#!/bin/bash
# SPDX-License-Identifier: Apache-2.0
# Check primary positions, expansion notes and the v1 projection in both dialects.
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
unknown = "unknown macro fragment specifier after `:`"
missing = "expected a macro fragment specifier after `:`, such as `expr` or `ty`"
total = failed = 0


def check(name, marked, message, *, category="parse", generated=False):
    global total, failed
    # Mark the intended occurrence explicitly. Column and width count Unicode characters.
    before, span, after = marked.split("@")
    source = before + span + after + "\n"
    line = before.count("\n") + 1
    column = len(before.rsplit("\n", 1)[-1]) + 1
    text = source.splitlines()[line - 1]
    margin = " " * len(str(line))
    projection = [{"version": "v1", "category": category, "line": line, "column": column}]
    for ext in ("rs", "rt"):
        total += 1
        file = Path(f"{name}.{ext}")
        file.write_bytes(source.encode())
        output = Path(f"{file}.object")
        result = subprocess.run([*command, "--output", output, file], capture_output=True)
        expected = (f"error: {message}\n{margin}--> {file}:{line}:{column}\n"
                    f"{margin} |\n{line} | {text}\n{margin} | {' ' * (column - 1)}{'^' * len(span)}\n")
        if generated:
            expected += (f"note: in the macro call at {file}:2:1\n"
                         "  |\n2 | make!();\n  | ^^^^^^^^\n")
        expected += "\nfound 1 error\n"
        try:
            actual = normalize(result.stderr.decode())
        except ValueError as exc:
            actual = str(exc)
        if (result.returncode != 1 or output.exists() or output.is_symlink()
                or result.stderr != expected.encode() or actual != projection):
            failed += 1
            print(f"Expected {category} at {file}:{line}:{column}, got {actual} "
                  f"(exit {result.returncode})", file=sys.stderr)
            print(result.stderr.decode(errors="replace"), file=sys.stderr)


# Earlier spellings in comments and other arms must not affect the position.
check("earlier", "macro_rules! pick { (bogus) => { 1 }; ($x:@bogus@) => { 2 }; }", unknown)
check("nested", """// bogus
macro_rules! pick {
    ($($($x:@bogus@),+);+) => { 7u8 };
}""", unknown)
check("missing", """macro_rules! pick {
    ($x:expr, $($y@:@),+) => { 7u8 };
}""", missing)
check("comment", "/* 雪 🌱 */ macro_rules! pick { ($x: /* bogus */ @bogus@) => { 7u8 }; }", unknown)
check("separator", "macro_rules! pick { [/* 雪 */ $x@:@, $y:expr] => { 7u8 }; }", missing)

# A function arrow in the matcher and one in a comment precede the mistake.
arrow = "expected `=>` between a macro matcher and its body"
check("arrow", """macro_rules! pick {
    (->) /* 雪 -> */ @->@ { 7u8 };
}""", arrow)
check("equal", "macro_rules! pick { (x) => { 0 }; () @=@ { 1 } }", arrow)
rule = "macro_rules! @pick@ { () -> { 7u8 }; }"
check("local_arrow", "fn probe() -> u8 { " + rule + " pick!() }", arrow)
check("generated_arrow", "macro_rules! make { () => { " + rule + " }; }\n"
      "make!();\nfn probe() -> u8 { pick!() }", arrow, generated=True)

# A non-ASCII identifier fails before fragment matching.
check("identifier", "/* 雪 */ macro_rules! @pick@ { ($名:片段) => { 7u8 }; }",
      "this macro's arguments or its expansion have a syntax error", category="other")

# Local and generated rules retain their original definition spans.
for kind, matcher, message in (("unknown", "$x:bogus", unknown), ("missing", "$x:", missing)):
    rule = "macro_rules! @pick@ { (" + matcher + ") => { 7u8 }; }"
    check("local_" + kind, "fn probe() -> u8 { " + rule + " pick!(1) }", message)
    check("generated_" + kind, "macro_rules! make { () => { " + rule + " }; }\n"
          "make!();\nfn probe() -> u8 { pick!(1) }", message, generated=True)

if failed:
    sys.exit(f"{failed} of {total} macro fragment span cases failed.")
print(f"All {total} macro fragment span cases passed.")
PY
