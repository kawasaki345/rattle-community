#!/bin/bash
# SPDX-License-Identifier: Apache-2.0
# Exercise inert attribute values before and after macro expansion.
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

python3 -IB -X utf8 - "$rattle" "${args[@]}" <<'PY'
from pathlib import Path
import subprocess
import sys

malformed = "something follows the end of this attribute"
restricted = "outside a `.rs` file, the only condition is `cfg(test)`"
total = failed = 0


def check(ext, source, message=None, line=1, span=None):
    global total, failed
    total += 1
    file = Path(f"case{total}.{ext}")
    output = Path(f"{file}.object")
    file.write_text(source + "\n", encoding="ascii")
    result = subprocess.run([*sys.argv[1:], "--output", output, file], capture_output=True)
    if message:
        text = source.splitlines()[line - 1]
        token = span or text
        offset = text.index(token)
        expected = (f"error: {message}\n --> {file}:{line}:{offset + 1}\n  |\n"
                    f"{line} | {text}\n  | {' ' * offset}{'^' * len(token)}\n\nfound 1 error\n")
        if (result.returncode == 1 and not output.exists() and not output.is_symlink()
                and result.stderr == expected.encode()):
            return
    elif (result.returncode == 0 and output.is_file() and not output.is_symlink()
          and output.stat().st_size > 0):
        return
    failed += 1
    print(f"Unexpected result for {file} (exit {result.returncode})\n{source}", file=sys.stderr)
    print(result.stderr.decode(errors="replace"), file=sys.stderr)


probe = "fn probe() -> u8 { 1 }"
for ext in ("rs", "rt"):
    for name in ("doc", "diagnostic::foo"):
        for value in ("true", "false", "1", '"text"', 'concat!("a", "b")'):
            check(ext, f"#[{name} = {value}]\n{probe}")

    # A boolean is a value, while a raw identifier may name a path component.
    for word in ("true", "false"):
        check(ext, f"#[diagnostic::r#{word}]\n{probe}")
        check(ext, f"#[diagnostic::{word}]\n{probe}",
              "expected a name" if ext == "rt" else malformed, span=word if ext == "rt" else None)
    for name in ("r#true", "trueish"):
        check(ext, f"#[doc = {name}]\n{probe}", malformed)
    check(ext, f"#[doc = path::value!()]\n{probe}")
    check(ext, 'macro_rules! emit { ($x:literal) => { #[doc = $x] fn probe() -> u8 { 1 } }; }\n'
               'emit!(false);')

    # Only quoted documentation should reach the derive.
    check(ext, 'macro_rules! Docs { derive() (struct Holder { #[doc = "keep"] field: u8, }) => {}; }\n'
               '#[derive(Docs)] struct Holder { #[doc = true] #[doc = "keep"] field: u8, }')

    for condition, value, error in (("all()", "true", None), ("all()", "!true", malformed),
                                    ("any()", "!true", None)):
        check(ext, f"#[cfg_attr({condition}, doc = {value})]\n{probe}",
              restricted if ext == "rt" else error)

    # The .rt parser catches some direct forms before the eraser sees them.
    # Emit the same tokens from a macro to exercise erasure in both modes.
    for value, early in (("!true", None), ("!1", None), ("total", None),
                         ("path::false", ("expected a name", "false")),
                         ('path::"text"', ("expected a name", '"text"')),
                         ("true trailing", ("expected `]`", "trailing")),
                         ("true, total", ("expected `]`", ",")),
                         ('!"hi"', None),
                         ("::1", ("expected a name", "1")),
                         ("true::f!()", ("expected `]`", "::")),
                         ("false!()", ("expected `]`", "!"))):
        attr = f"#[doc = {value}]"
        message, span = early if early and ext == "rt" else (malformed, None)
        check(ext, f"{attr}\n{probe}", message, span=span)
        check(ext, f"macro_rules! emit {{ () => {{ {attr} {probe} }}; }}\nemit!();", malformed, line=2)

if failed:
    sys.exit(f"{failed} of {total} attribute cases failed.")
print(f"All {total} attribute cases passed.")
PY
