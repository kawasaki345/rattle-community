#!/bin/bash
# SPDX-License-Identifier: Apache-2.0
# Compare constant cycle locations with the previous compiler using the same corpus.
# Adapted examples from AlxcBTW's Open Rattle PR 1054.
set -euo pipefail
export LC_ALL=C
if [[ $# = 0 ]]; then set -- new; fi
if [[ $# != 1 || ( $1 != old && $1 != new ) ]]; then
  echo "Usage: bash $0 [old|new]" >&2
  exit 2
fi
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

python3 -IB -X utf8 - "$1" "$rattle" "${args[@]}" <<'PY'
from pathlib import Path
import subprocess
import sys

mode = sys.argv[1]
cycle = "this constant's value depends on itself"
depth = "interpreting this nests calls more deeply than `--max-interpreted-call-depth` allows"
pending = "this depends on itself, or on an item that has an error"
accepted = refused = failed = 0


def check(name, source, *errors):
    global accepted, refused, failed
    for ext in ("rt", "rs"):
        file = Path(f"{name}.{ext}")
        output = Path(f"{file}.object")
        file.write_text(source + "\n", encoding="ascii")
        result = subprocess.run([*sys.argv[2:], "--output", output, file], capture_output=True, timeout=60)
        if errors:
            refused += 1
            expected = ""
            for message, line, span in errors:
                text = source.splitlines()[line - 1]
                # The interpreter marks only the first character. The resolver marks the item.
                offset = text.rindex(span) if isinstance(span, str) else 0
                width = span if isinstance(span, int) else len(span or text)
                expected += (f"error: {message}\n --> {file}:{line}:{offset + 1}\n  |\n"
                             f"{line} | {text}\n  | {' ' * offset}{'^' * width}\n\n")
            expected += f"found {len(errors)} error{'s' if len(errors) != 1 else ''}\n"
            if (result.returncode == 1 and not output.exists() and not output.is_symlink()
                    and result.stderr == expected.encode()):
                continue
        else:
            accepted += 1
            if (result.returncode == 0 and output.is_file() and not output.is_symlink()
                    and output.stat().st_size > 0):
                continue
        failed += 1
        print(f"Unexpected {mode} result for {file} (exit {result.returncode})", file=sys.stderr)
        print(result.stderr.decode(errors="replace"), file=sys.stderr)


def missed(name, source, message=depth, span=1, line=1, extra=()):
    old = [(message, line, span), *extra]
    check(name, source, *(old if mode == "old" else [(cycle, line, None)]))


check("existing", "const RATE: usize = EDGE;\nconst EDGE: usize = RATE;", (cycle, 1, None))
place = "const RATE: usize = { let mut slots = [0; 2]; slots[EDGE] = 1; slots[0] };"
missed("place", place + "\nconst EDGE: usize = RATE;", extra=[(depth, 2, 1)])
check("place_ok", place + "\nconst EDGE: usize = 1;")
cell = "#[derive(Clone, Copy)] struct Cell { level: usize, lane: usize }\n"
missed("base", cell + "const RATE: Cell = Cell { level: 1, ..RATE };", line=2)
check("base_ok", cell + "const RATE: Cell = Cell { level: 1, ..EDGE };\n"
      "const EDGE: Cell = Cell { level: 0, lane: 1 };")

# Each expression names RATE once. Its neighbor uses an independent constant.
for name, value, message, span in (
    ("repeat", "{ let _ = [0u8; RATE]; 2 }", pending, "RATE"),
    ("start", "{ let _ = RATE..3; 1 }", depth, 1),
    ("end", "{ let _ = 0..=RATE; 1 }", pending, 1),
    ("raw", "{ let xs = [0; 2]; let _ = &raw const xs[RATE]; 1 }", depth, 1),
    ("raw_mut", "{ let mut xs = [0; 2]; let _ = &raw mut xs[RATE]; 1 }", depth, 1),
    ("body", "do { RATE } finally {}", depth, 1),
    ("cleanup", "do { 1 } finally { let _ = RATE; }", depth, 1),
    ("for_body", "{ for _ in 0..2 { let _ = RATE; } 1 }", pending, 1),
):
    missed(name, f"const RATE: usize = {value};", message, span)
    check(name + "_ok", f"const RATE: usize = {value.replace('RATE', 'EDGE')};\nconst EDGE: usize = 1;")

# Some forms also fail later checks. The resolver reports the syntactic cycle first.
missed("return_value", "const RATE: () = { return RATE; };",
       "a constant or a `finally` block can't return", "return RATE")
missed("try_operand", "const RATE: usize = { let _ = RATE?; 1 };",
       "`?` needs an `Option`, a `Result` or a `ControlFlow`, but this is `usize`", "RATE?")
missed("await_operand", "const RATE: usize = { let _ = RATE.await; 1 };",
       "`await` needs an `async` function or block", "RATE.await")
missed("for_iterator", "const RATE: usize = { for _ in RATE { } 1 };",
       "`usize` doesn't implement `IntoIterator`", "RATE")
missed("callee", "const RATE: usize = RATE();", "`usize` can't be called", "RATE")
check("callee_ok", "const fn result() -> usize { 1 }\nconst RATE: usize = result();")

# A local item can hide the outer constant. A closure doesn't run at definition time.
check("local_count", "const RATE: usize = { const RATE: usize = 1; let _ = [0u8; RATE]; 2 };")
check("local_call", "const RATE: usize = { const fn RATE() -> usize { 1 } RATE() };")
check("closure", "const RATE: usize = { let _ = || RATE; 1 };")

# A generic type argument can have exactly the enclosing constant's name.
alias = "type RATE = u8;\n"
generic = alias + "const fn width<T>() -> usize { 2 }\n"
check("same_name", generic + "const RATE: usize = width::<RATE>();")
check("qualified", generic + "const RATE: usize = width::<crate::RATE>();")
check("cross_name", generic + "const RATE: usize = SIZE + 1;\nconst SIZE: usize = width::<RATE>();")
check("annotation", alias + "const RATE: usize = { let _: Option<RATE> = None; 1 };")
check("constructor", alias + "#[derive(Clone, Copy)] struct Holder<T>(T);\n"
      "const RATE: usize = Holder::<RATE>(1).0 as usize;")
check("const_argument", "const fn width<const N: usize>() -> usize { N }\n"
      "const EDGE: usize = 1;\nconst RATE: usize = width::<EDGE>();")

if failed:
    sys.exit(f"{failed} of {accepted + refused} {mode} cases failed")
print(f"{mode}: {accepted} accepted, {refused} exact refusals")
PY
