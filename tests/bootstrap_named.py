"""Compare checked Named values from two trusted, stationary Stage 0 projects."""

import argparse
from collections import Counter
import hashlib
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile


HEADER = re.compile(rb"record \{failures = \[\]; count = (?:0|[1-9][0-9]*); own = ")
CHUNK = 1 << 20


def check_project(root, names):
    for file in ("antt-project.json", "src/Lib.antt", *(f"src/{name}.antt" for name in names)):
        path = root / file
        if not path.is_file() or not path.stat().st_size or not os.access(path, os.R_OK):
            raise ValueError(f"missing, empty or unreadable {file}")
    with (root / "src/Lib.antt").open("rb") as index:
        registrations = Counter(line.removesuffix(b"\n") for line in index)
    for name in names:
        if registrations[f"pub mod {name}".encode()] != 1:
            raise ValueError(f"missing or duplicate registration for {name}")
        # An imported value can also normalize. Require the generated local
        # declaration and read only the prefix of the potentially huge body.
        with (root / f"src/{name}.antt").open("rb") as source:
            while line := source.readline(1024):
                if line == b"abbrev pub value : Named\n":
                    if source.read(8) != b"value = ":
                        raise ValueError(f"missing definition in {name}")
                    break
                while line and not line.endswith(b"\n"):
                    line = source.readline(CHUNK)
            else:
                raise ValueError(f"missing local Named value in {name}")


def preflight(args):
    if not re.fullmatch(r"[1-9][0-9]{0,13}", args.process_mib) or int(args.process_mib) >= 1 << 44:
        raise ValueError("expected positive MiB with a byte count that fits in 64 bits")
    if not args.antt.is_absolute() or not args.antt.is_file() or not os.access(args.antt, os.X_OK):
        raise ValueError("expected an absolute path to the checker executable")
    if len(set(args.modules)) != len(args.modules) or any(
        not re.fullmatch(r"(?:Crate|Imported)_[A-Za-z_][A-Za-z0-9_]*", name) for name in args.modules
    ):
        raise ValueError("expected distinct Crate_ or Imported_ module names")

    paths = (args.before_work, args.after_work, args.before_cache, args.after_cache)
    for cache in (args.before_cache, args.after_cache):
        if not cache.is_absolute() or (cache.exists() and not cache.is_dir()):
            raise ValueError("expected absolute cache directory paths")
    if len({path.resolve() for path in paths}) != len(paths):
        raise ValueError("expected distinct projects and caches")
    for root in (args.before_work, args.after_work):
        check_project(root, args.modules)


def normalize(args, side, work, cache, name, output):
    env = {**os.environ, "ANTT_CACHE_DIR": str(cache)}
    limits = ["--step-limit", "400000000000", "--memory-limit", "256GiB",
              "--process-memory", f"{args.process_mib}MiB"]
    module = f"src/{name}.antt"
    for action in ("check", "nf"):
        tail = [*limits, module] if action == "check" else ["--whole", *limits, module, "value"]
        with tempfile.TemporaryFile() as log:
            result = subprocess.run([args.antt, action, "-j", "1", *tail], cwd=work, env=env,
                                    stdin=subprocess.DEVNULL, stderr=log,
                                    stdout=output if action == "nf" else log)
            if result.returncode:
                # Normal forms stay in their own file, even on failure.
                end = log.seek(0, os.SEEK_END)
                log.seek(max(0, end - 4096))
                detail = log.read(4096).decode("utf-8", errors="replace").rstrip("\r\n")
                status = f"{name} {side} {action} exited {result.returncode}"
                raise ValueError(f"{status}\n{detail}" if detail else status)
    output.seek(0)
    if not HEADER.match(output.read(512)):
        raise ValueError(f"{name} {side} missing or unsuccessful Named result")
    output.seek(-2, os.SEEK_END)
    if output.read(2) != b"}\n":
        raise ValueError(f"{name} {side} incomplete Named result")
    output.seek(0)


def compare(args, name):
    with tempfile.TemporaryFile() as before, tempfile.TemporaryFile() as after:
        normalize(args, "before", args.before_work, args.before_cache, name, before)
        normalize(args, "after", args.after_work, args.after_cache, name, after)
        digest = hashlib.sha256()
        size = 0
        while True:
            chunk = before.read(CHUNK)
            if chunk != after.read(CHUNK):
                raise ValueError(f"{name} normal forms differ")
            if not chunk:
                return f"match {name} {size} {digest.hexdigest()}"
            digest.update(chunk)
            size += len(chunk)


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("before_work", type=Path)
    parser.add_argument("after_work", type=Path)
    parser.add_argument("modules", metavar="MODULE", nargs="+")
    parser.add_argument("--antt", required=True, type=Path)
    parser.add_argument("--process-mib", required=True)
    parser.add_argument("--before-cache", type=Path, required=True)
    parser.add_argument("--after-cache", type=Path, required=True)
    args = parser.parse_args()
    try:
        preflight(args)
        matches = [compare(args, name) for name in args.modules]
    except (OSError, RuntimeError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    print(*matches, sep="\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
