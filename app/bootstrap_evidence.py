"""Check a trusted bootstrap.sh log, driver status and saved compiler trees.

A matching build is not a proof. Do not run the comparison on a changing tree.
"""

import argparse
import json
from pathlib import Path
import re
import stat
import sys

from app.bootstrap_artifacts import compare


_EQUAL = b"Stages 4 and 5 are equal. The compiler is build/rattle, and no theorem covers it."
_LINE_LIMIT = 1 << 20


def inspect_build(log: Path, build: Path, exit_code: int | None = None) -> dict:
    if exit_code is not None and (type(exit_code) is not int or not 0 <= exit_code <= 255):
        raise ValueError("invalid driver status")
    if not stat.S_ISREG(log.lstat().st_mode):
        raise ValueError("expected regular log")
    result = {
        "schema": 1, "status": "incomplete", "driver_exit": exit_code, "stage": None,
        "syntax_batches": None, "named_crates": 0, "mir_batches": None,
        "matched_files": None, "compiler_sha256": None,
    }
    expected = 0
    announced = False
    digest = None
    with log.open("rb") as stream:
        while raw := stream.readline(_LINE_LIMIT + 1):
            if len(raw) > _LINE_LIMIT:
                raise ValueError("log line too long")
            if not raw.endswith(b"\n"):
                if exit_code == 0:
                    raise ValueError("truncated final line")
                break
            line = raw[:-1].removesuffix(b"\r")
            if announced:
                match = re.fullmatch(rb"([a-f0-9]{64})  build/rattle", line)
                if not match or digest is not None:
                    raise ValueError("unexpected bootstrap trailer")
                digest = match[1].decode("ascii")
            elif line == _EQUAL:
                if expected != 6:
                    raise ValueError("premature comparison")
                announced = True
            elif stage := re.fullmatch(rb"Stage ([0-9]+)", line):
                if expected >= 6 or stage[1] != str(expected).encode():
                    raise ValueError("unexpected stage")
                result["stage"] = expected
                expected += 1
            elif result["stage"] == 1:
                if line.startswith(b"names: "):
                    result["named_crates"] += 1
                elif batches := re.fullmatch(rb"(syntax|MIR): ([0-9]{1,12}) batches", line):
                    key = "syntax_batches" if batches[1] == b"syntax" else "mir_batches"
                    result[key] = int(batches[2])

    if exit_code is None:
        return result
    if exit_code:
        result["status"] = "failed"
        return result
    if digest is None:
        raise ValueError("missing final comparison or digest")
    files = compare(build, digest)
    result.update(status="equal", matched_files=files, compiler_sha256=digest)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("log", type=Path)
    parser.add_argument("build", type=Path)
    parser.add_argument("--exit-code", type=int, action="append",
                        help="actual bootstrap.sh status, specify once or omit if unknown")
    args = parser.parse_args()
    if args.exit_code and len(args.exit_code) != 1:
        parser.error("--exit-code may only be specified once")
    try:
        result = inspect_build(args.log, args.build, args.exit_code[0] if args.exit_code else None)
    except (OSError, ValueError, RecursionError):
        result = {"schema": 1, "status": "invalid"}
    print(json.dumps(result))
    return {"equal": 0, "failed": 1}.get(result["status"], 2)


if __name__ == "__main__":
    sys.exit(main())
