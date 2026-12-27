#!/bin/bash
# SPDX-License-Identifier: Apache-2.0
# Distinguish duplicate matcher bindings from choices at a call site.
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
duplicate = "this macro variable is already bound in this rule"
ambiguous = "the macro matcher has more than one choice in this rule"
malformed = "these rules are malformed, or have an unsupported fragment"
total = failed = 0


def check(name, marked, message=None, *, generated=False):
    global total, failed
    # Only a refusal marks an excerpt. The second name can follow the first
    # on the same line, so searching for its spelling would be ambiguous.
    if message:
        before, span, after = marked.split("@")
        source = before + span + after
        line = before.count("\n") + 1
        column = len(before.rsplit("\n", 1)[-1]) + 1
        text = source.splitlines()[line - 1]
        margin = " " * len(str(line))
        category = "parse" if message == duplicate else "other"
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
                             "  |\n2 | make!();\n  | ^^^^^^^^\n")
            expected += "\nfound 1 error\n"
            try:
                actual = normalize(result.stderr.decode())
            except ValueError as exc:
                actual = str(exc)
            if (result.returncode == 1 and not output.exists() and not output.is_symlink()
                    and result.stderr == expected.encode() and actual == projection):
                continue
            print(f"Expected {projection}, got {actual}", file=sys.stderr)
        elif (result.returncode == 0 and output.is_file()
              and not output.is_symlink() and output.stat().st_size > 0):
            continue
        failed += 1
        print(f"Unexpected result for {file} (exit {result.returncode})", file=sys.stderr)
        print(result.stderr.decode(errors="replace"), file=sys.stderr)


check("same", "macro_rules! pick { ($x:expr, $@x@:expr) => { 7u8 }; }", duplicate)
check("different", "macro_rules! pick { ($word:ident, /* 雪 */ $@word@:ty) => { 7u8 }; }", duplicate)
check("nested", """macro_rules! pick {
    ($x:expr, $($($@x@:expr),+);+) => { 7u8 };
}""", duplicate)
check("precedence", "macro_rules! pick { ($x:expr, $@x@:bogus) => { 7u8 }; }", duplicate)

# A local or generated rule retains the macro name and any expansion note.
rule = "macro_rules! @pick@ { ($x:expr, $x:expr) => { 7u8 }; }"
check("local", "fn probe() -> u8 { " + rule + " pick!(1, 2) }", duplicate)
check("generated", "macro_rules! make { () => { " + rule + " }; }\n"
      "make!();\nfn probe() -> u8 { pick!(1, 2) }", duplicate, generated=True)

for name, matcher in (("number", "$0:expr, $0:expr"), ("underscore", "$_:expr, $_:expr"),
                      ("no_colon", "$x:expr, $x")):
    check(name, "macro_rules! @pick@ { (" + matcher + ") => { 7u8 }; }", malformed)
check("arms", """macro_rules! pick { (x $item:ident) => { 3u8 }; (y $item:expr) => { $item }; }
fn probe() -> u8 { pick!(x val) + pick!(y 4u8) }""")

# At the first token the matcher already has a choice. Continuing would
# give one complete match in the first case and none in the second.
for name, matcher in (("one", "$($i:ident)* $j:ident"),
                      ("none", "$($i:ident)* $j:ident, $k:ident"),
                      ("at_end", "$(a)? $(a)?")):
    check(name, "macro_rules! pick { (" + matcher + ") => { 7u8 }; }\n"
          "fn probe() -> u8 { @pick!(a)@ }", ambiguous)
check("separator", """macro_rules! pick { ($($i:tt)* ; $x:expr) => { 7u8 }; }
fn probe() -> u8 { @pick!(a b; 1)@ }""", ambiguous)
check("indirect", """macro_rules! pick { ($($i:tt)* ; $x:expr) => { 7u8 }; }
macro_rules! wrap { () => { pick!(a b; 1) }; }
fn probe() -> u8 { @wrap!()@ }""", ambiguous)
check("no_rule", """macro_rules! pick { ($i:ident) => { 7u8 }; }
fn probe() -> u8 { @pick!(1)@ }""", "no rule of the macro matches these arguments")
check("delimited", """macro_rules! pick { ($($i:ident)* ; $j:ident) => { 7u8 }; }
fn probe() -> u8 { pick!(; a) }""")

if failed:
    sys.exit(f"{failed} of {total} macro binding cases failed.")
print(f"All {total} macro binding cases passed.")
PY
