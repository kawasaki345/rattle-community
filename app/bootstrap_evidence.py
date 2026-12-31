"""Check a trusted bootstrap.sh log, driver status and saved compiler trees.

A matching build is not a proof. Do not run the comparison on a changing tree.
"""

import argparse
import hashlib
import json
from pathlib import Path
import re
import stat
import sys

from app.bootstrap_artifacts import compare


_EQUAL = b"Stages 4 and 5 are equal. The compiler is build/rattle, and no theorem covers it."
_LINE_LIMIT = 1 << 20
# Only the original group can retry in pairs. A refused pair goes to singletons.
_MIR_RETRY = re.compile(
    rb"MIR: Together(?:Pair)?(?:0|[1-9][0-9]*) reached the process memory limit, "
    rb"retrying individual batches"
    rb"|MIR: Together(?:0|[1-9][0-9]*) reached the process memory limit, retrying in pairs"
)
_SPLIT = re.compile(rb"splitting (Imported|Crate)_([A-Za-z_]\w*) after reaching the process memory limit")
_SMALL_RETRY = re.compile(
    rb"names retry: Crate_([A-Za-z_]\w*) reached the process memory limit, "
    rb"retrying with import rounds"
)
_PIECES = re.compile(rb"code: ([1-9][0-9]{0,18}) pieces")
_PIECE_RETRY = re.compile(
    rb"assembly: PieceGroup(0|[1-9][0-9]{0,18}) reached the process memory limit, "
    rb"retrying individual pieces"
)


def _count_assembly(line, result, count):
    """Only auto groups can retry. Their starts are aligned even for a short tail."""
    if not result["mir_batches"] or re.fullmatch(rb"MIR: [0-9]{1,12} batches", line):
        return 0
    if line.startswith(b"code:"):
        marker = _PIECES.fullmatch(line)
        size = int(marker[1]) if marker else 0
        return size if size < (1 << 63) else 0
    if count and (retry := _PIECE_RETRY.fullmatch(line)):
        first = int(retry[1])
        if first < count and first % 4 == 0:
            result["memory_events"]["piece_groups"] += 1
    return count


def _count_split(line, result, crate):
    """Count visible messages across attempts, keeping names out of the report."""
    if not result["syntax_batches"] or result["mir_batches"]:
        return None
    if line.startswith(b"names: "):
        return line[7:]
    match = _SPLIT.fullmatch(line)
    if match and match[2] == crate:
        key = "imports" if match[1] == b"Imported" else "finishes"
        result["memory_events"][key] += 1
    return crate


def _count_small(line, result, pending):
    """Consume at most one retry per announcement, independent of split counters."""
    if not result["syntax_batches"] or result["mir_batches"] is not None:
        return None
    if line.startswith((b"syntax:", b"MIR:")):
        return None
    if line.startswith(b"names:"):
        return line[7:] if line.startswith(b"names: ") else None
    match = _SMALL_RETRY.fullmatch(line)
    if match and match[1] == pending:
        result["memory_events"]["small_crates"] += 1
        return None
    return pending


def _workload_line(line, result, names):
    """Count progress. For resumed builds, return a fingerprint at the MIR marker."""
    if line.startswith(b"names: "):
        if names is not None:
            if not result["syntax_batches"] or result["mir_batches"] or not line[7:].strip():
                raise ValueError("unexpected crate name")
            names.update(line + b"\n")
        result["named_crates"] += 1
        return None

    batches = re.fullmatch(rb"(syntax|MIR): ([0-9]{1,12}) batches", line)
    if not batches:
        # The grouped worker reports its first item ID, not a batch count.
        # Only a planned attempt can have a memory fallback.
        if result["mir_batches"] and _MIR_RETRY.fullmatch(line):
            if "memory_events" in result:
                result["memory_events"]["mir_groups"] += 1
            return None
        if names is not None and line.startswith((b"syntax:", b"names:", b"MIR:")):
            raise ValueError("invalid workload marker")
        return None
    key = "syntax_batches" if batches[1] == b"syntax" else "mir_batches"
    count = int(batches[2])
    if names is not None and (not count or result[key] is not None):
        raise ValueError("invalid or repeated batch count")
    result[key] = count
    if names is not None and key == "mir_batches":
        if not result["named_crates"]:
            raise ValueError("missing named crates")
        return result["syntax_batches"], names.digest(), count
    return None


def inspect_build(log: Path, build: Path, exit_code: int | None = None, *,
                  stage1_restarts: int | None = None, memory_events: bool = False,
                  piece_events: bool = False, driver_signal: int | None = None,
                  small_events: bool = False) -> dict:
    if not all(type(option) is bool for option in (memory_events, piece_events, small_events)):
        raise ValueError("invalid memory event option")
    if exit_code is not None and (type(exit_code) is not int or not 0 <= exit_code <= 255):
        raise ValueError("invalid driver status")
    if driver_signal is not None:
        if type(driver_signal) is not int or not 1 <= driver_signal <= 64:
            raise ValueError("invalid Linux driver signal")
        if exit_code is not None:
            raise ValueError("conflicting driver statuses")
    if not stat.S_ISREG(log.lstat().st_mode):
        raise ValueError("expected regular log")
    result = {
        "schema": 1, "status": "incomplete", "driver_exit": exit_code, "stage": None,
        "syntax_batches": None, "named_crates": 0, "mir_batches": None,
        "matched_files": None, "compiler_sha256": None,
    }
    resumed = stage1_restarts is not None
    if resumed:
        if type(stage1_restarts) is not int or stage1_restarts < 1:
            raise ValueError("invalid restart count")
        result.update(schema=2, stage1_restarts=stage1_restarts)
    crate = None
    pieces = 0
    piece_events = piece_events or small_events
    if memory_events or piece_events:
        result.update(schema=3, memory_events={"imports": 0, "finishes": 0, "mir_groups": 0})
    if piece_events:
        result["schema"] = 4
        result["memory_events"]["piece_groups"] = 0
    if driver_signal is not None:
        result.update(schema=5, driver_signal=driver_signal)
    if small_events:
        result["schema"] = 6
        result["memory_events"]["small_crates"] = 0
    pending = None
    repeats = 0
    workload = None
    names = hashlib.sha256() if resumed else None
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
                if resumed and result["stage"] == 1:
                    if result["mir_batches"] is None:
                        raise ValueError("restart or transition before the MIR plan")
                    if stage[1] == b"1":
                        repeats += 1
                        if repeats > stage1_restarts:
                            raise ValueError("unexpected restart")
                        result.update(syntax_batches=None, named_crates=0, mir_batches=None)
                        crate = None
                        pending = None
                        pieces = 0
                        names = hashlib.sha256()
                        continue
                if expected >= 6 or stage[1] != str(expected).encode():
                    raise ValueError("unexpected stage")
                result["stage"] = expected
                expected += 1
            elif result["stage"] == 1:
                current = _workload_line(line, result, names)
                if memory_events or piece_events:
                    crate = _count_split(line, result, crate)
                if piece_events:
                    pieces = _count_assembly(line, result, pieces)
                if small_events:
                    pending = _count_small(line, result, pending)
                if current is not None:
                    if workload is not None and workload != current:
                        raise ValueError("different Stage 1 workload")
                    workload = current

    if resumed and repeats != stage1_restarts:
        raise ValueError("restart count mismatch")
    # Only a confirmed normal exit of zero may reach the tree comparison.
    if driver_signal is not None or exit_code:
        result["status"] = "failed"
        return result
    if exit_code is None:
        return result
    if digest is None:
        raise ValueError("missing final comparison or digest")
    files = compare(build, digest)
    result.update(status="resumed_equal" if resumed else "equal",
                  matched_files=files, compiler_sha256=digest)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("log", type=Path)
    parser.add_argument("build", type=Path)
    outcome = parser.add_mutually_exclusive_group()
    outcome.add_argument("--exit-code", type=int, action="append",
                         help="actual driver exit code, specify once or omit if unknown")
    outcome.add_argument("--driver-signal", type=int, action="append",
                         help="observed terminating Linux signal number (1–64), specify once")
    parser.add_argument("--stage1-restarts", type=int, action="append",
                        help="exact number of Stage 1 restarts after MIR planning")
    parser.add_argument("--memory-events", action="count", default=0,
                        help="count visible Stage 1 memory fallback messages across attempts")
    parser.add_argument("--piece-events", action="count", default=0,
                        help="include memory events and Stage 1 assembly group retry messages")
    parser.add_argument("--small-events", action="count", default=0,
                        help="include piece events and announced small-crate retries")
    args = parser.parse_args()
    if args.small_events > 1:
        parser.error("--small-events may only be specified once")
    if args.piece_events > 1:
        parser.error("--piece-events may only be specified once")
    if args.memory_events > 1:
        parser.error("--memory-events may only be specified once")
    if args.exit_code and len(args.exit_code) != 1:
        parser.error("--exit-code may only be specified once")
    if args.driver_signal and len(args.driver_signal) != 1:
        parser.error("--driver-signal may only be specified once")
    if args.stage1_restarts and len(args.stage1_restarts) != 1:
        parser.error("--stage1-restarts may only be specified once")
    restarts = args.stage1_restarts[0] if args.stage1_restarts else None
    try:
        result = inspect_build(args.log, args.build, args.exit_code[0] if args.exit_code else None,
                               driver_signal=args.driver_signal[0] if args.driver_signal else None,
                               stage1_restarts=restarts, memory_events=bool(args.memory_events),
                               piece_events=bool(args.piece_events), small_events=bool(args.small_events))
    except (OSError, ValueError, RecursionError):
        schema = 2 if restarts is not None else 1
        if args.memory_events:
            schema = 3
        if args.piece_events:
            schema = 4
        if args.driver_signal:
            schema = 5
        if args.small_events:
            schema = 6
        result = {"schema": schema, "status": "invalid"}
    print(json.dumps(result))
    return {"equal": 0, "resumed_equal": 0, "failed": 1}.get(result["status"], 2)


if __name__ == "__main__":
    sys.exit(main())
