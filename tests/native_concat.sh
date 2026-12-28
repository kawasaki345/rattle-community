#!/bin/bash
# SPDX-License-Identifier: Apache-2.0
# Exercise the decimal suffix cases of vincentkoc's Rattle PR 21.
# Unproved linking is for these trusted local output tests only.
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

python3 -IB -X utf8 - "$stage" "$rattle" "${args[@]}" <<'PY'
from pathlib import Path
import subprocess
import sys

stage = Path(sys.argv[1])
libraries = [stage / f"{crate}.object" for crate in ("core", "os", "access", "heap", "global", "alloc", "std")]
message = "`concat!` takes strings, characters, numbers and booleans, as literals"
prefix = "fn main() -> u8 { let _ = std::io::write(1, "
total = failed = 0


def check(call, expected=None):
    global total, failed
    source = prefix + call + ".as_bytes()); 0 }"
    for ext in ("rt", "rs"):
        total += 1
        file = Path(f"case{total}.{ext}")
        obj = Path(f"{file}.object")
        file.write_text(source + "\n", encoding="ascii")
        result = subprocess.run([*sys.argv[2:], "--output", obj, file], capture_output=True, timeout=60)
        if expected is None:
            diagnostic = (f"error: {message}\n --> {file}:1:{len(prefix) + 1}\n  |\n"
                          f"1 | {source}\n  | {' ' * len(prefix)}{'^' * len(call)}\n\nfound 1 error\n")
            if (result.returncode == 1 and not obj.exists() and not obj.is_symlink()
                    and result.stderr == diagnostic.encode()):
                continue
        elif (result.returncode == 0 and obj.is_file() and not obj.is_symlink()
              and obj.stat().st_size > 0):
            exe = Path(f"{file}.bin")
            subprocess.run([sys.argv[2], "link", "--unproved", "--crate-name", "app",
                            "--output", exe, obj, *libraries], check=True, timeout=60)
            exe.chmod(0o700)
            result = subprocess.run([f"./{exe}"], capture_output=True, timeout=5)
            if result.returncode == 0 and result.stdout == expected and not result.stderr:
                continue
            print(f"Expected {expected!r}, got {result.stdout!r}", file=sys.stderr)
        failed += 1
        print(f"Unexpected result for {file} (exit {result.returncode}): {call}", file=sys.stderr)
        print(result.stderr.decode(errors="replace"), file=sys.stderr)


# A float suffix preserves decimal digits, even without a point or exponent.
check('concat!(0007f64, " ", -0_1_f32)', b"0007 -01")
check('concat![0__07__f32, ":", -00_9f64, ":", 00_9_u8,]', b"007:-009:9")
check('concat!{00f32, "/", -0_f64, "/", 000usize}', b"00/-0/0")
check('concat!("left[", concat!(003_f64, "|", -004f32), "]right")', b"left[003|-004]right")

# In hex these letters and digits are part of the integer.
check('concat!(007u8, "/", 007, "/", 0xff32, "/", 0xf64, "/", 0x1_f32)', b"7/7/65330/3940/7986")
check('concat!{0b11, "/", 0o17, "/", -0x2a, "/", 0_0_1i64}', b"3/15/-42/1")
check('concat![00_2.5_0f32, "|", 0_1e+0_2f64, "|", -00_1E-2,]', b"002.50|01e+02|-001E-2")
check("""concat!("a", 'b', true, concat![":", -0_2, ":", 0o1_0], false)""", b"abtrue:-2:8false")

for value in ("1f16", "1.5f16", "1e+02f96", "1.2u8", "1F32", "1f_32", "1f32_", "_01f32",
              "0b1f32", "0b_1_f64", "0o7f64", "0o_7_f32"):
    check(f"concat!({value})")

if failed:
    sys.exit(f"{failed} of {total} concat cases failed.")
print(f"All {total} concat cases passed.")
PY
