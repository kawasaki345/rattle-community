"""Reconstruct survey requests from a trusted, stationary assembly directory."""

from hashlib import sha256
from itertools import product, zip_longest
import json
from pathlib import Path
import re
import stat
from string import ascii_lowercase
import sys
from typing import Iterator

from app.bootstrap_artifacts import _kind


def _rows(path: Path) -> Iterator[bytes]:
    if _kind(path) != stat.S_IFREG:
        raise ValueError("expected a regular survey file")
    with path.open("rb") as source:
        for row in source:
            if not row.endswith(b"\n") or b"\0" in row or b"\r" in row or row == b"\n":
                raise ValueError("invalid survey row")
            yield row[:-1]


def _suffixes() -> Iterator[str]:
    # GNU split reserves the last leading letter to extend the suffix.
    # The first transition is from yz to zaaa.
    prefix = ""
    while True:
        for first in ascii_lowercase[:-1]:
            for rest in product(ascii_lowercase, repeat=len(prefix) + 1):
                yield prefix + first + "".join(rest)
        prefix += "z"


_CONS = '" ∷ '.encode()
_ITEMS = (b"code", b"stub", b"missing", b"constant", b"data", b"zeros", b"local")


def _strings(path: Path) -> Iterator[bytes]:
    """Read the current flat List String printer format, one saved evaluation at a time."""
    if _kind(path) != stat.S_IFREG:
        raise ValueError("expected a regular survey result")
    data = path.read_bytes()
    if not data.endswith(b"[]\n") or any(c in data for c in (b"\0", b"\r", b"\\")):
        raise ValueError("invalid survey result")
    start = 0
    while start < len(data) - 3:
        end = data.find(b'"', start + 1)
        if not data.startswith(b'"', start) or end < 0 or not data.startswith(_CONS, end):
            raise ValueError("invalid survey list")
        value = data[start + 1:end]
        if b"\n" in value or not value.endswith(b";"):
            raise ValueError("invalid survey string")
        yield value[:-1]
        start = end + len(_CONS)


def _raw_rows(path: Path) -> Iterator[bytes]:
    """Recover projected rows, matching survey_one answers to requests in order."""
    main = path.name == "SurveyMain"
    runtime = path.name == "SurveyRuntime"
    requests = None if main or runtime else _rows(path.with_name(path.name[6:]))
    count = 0
    for value in _strings(path):
        count += 1
        fields = value.split(b";")
        if main:
            if count != 1 or len(fields) != 1:
                raise ValueError("unexpected entry point")
        else:
            # Survey.words leaves one space before the separator. Survey.needs does not.
            head = fields.pop(0)
            if not head.endswith(b" "):
                raise ValueError("invalid survey item")
            kind, number, size, align, pointers, item = head[:-1].split(b" ", 5)
            if not all(n.isdigit() and (n == b"0" or not n.startswith(b"0"))
                       for n in (number, size, align, pointers)):
                raise ValueError("invalid survey metadata")
            if not item or item.strip() != item or kind not in _ITEMS:
                raise ValueError("invalid item name or kind")
            if runtime and (fields or kind not in (b"code", b"zeros")):
                raise ValueError("invalid runtime item")
            if requests is not None and next(requests, None) != item:
                raise ValueError("survey answer does not match its request")
            yield head[:-1]
        for row in fields:
            label, _, dependency = row.partition(b" ")
            if label != b"needs" or not dependency or dependency != dependency.strip():
                raise ValueError("invalid survey dependency")
            yield row
    if (main and not count) or (requests is not None and next(requests, None) is not None):
        raise ValueError("missing survey answer")


def _checked_rows(path: Path) -> Iterator[bytes]:
    for projected, answer in zip_longest(_rows(path), _raw_rows(path.with_suffix(""))):
        if projected != answer:
            raise ValueError("inconsistent survey projection")
        yield projected


def check_survey(work: Path, *, jobs: int | None = None, batch_limit: int | None = None,
                 raw_results: bool = False) -> dict:
    """Check coverage, optionally verifying the split and the saved raw responses."""
    if type(raw_results) is not bool:
        raise ValueError("invalid raw result option")
    if jobs is not None or batch_limit is not None:
        if type(jobs) is not int or not 1 <= jobs <= 9999:
            raise ValueError("invalid survey jobs")
        if type(batch_limit) is not int or not 40 <= batch_limit <= 9223372036854775807:
            raise ValueError("invalid survey batch limit")
    if _kind(work) != stat.S_IFDIR:
        raise ValueError("expected an assembly directory")
    names = {p.name for p in work.iterdir()}
    pending_files = {name for name in names if name.startswith("_") or
                     (name.startswith("Survey") and name.endswith(".lines"))}
    if raw_results:
        pending_files.update(n for n in names if n.startswith("Survey") and not n.endswith(".log"))
    seen: set[bytes] = set()
    todo: set[bytes] = set()
    digest = sha256()

    def responses(name: str) -> None:
        if name not in pending_files:
            raise ValueError("missing survey response")
        pending_files.remove(name)
        if raw_results and name != "SurveyStatics.lines":
            raw = name.removesuffix(".lines")
            if raw not in pending_files:
                raise ValueError("missing raw survey result")
            pending_files.remove(raw)
            rows = _checked_rows(work / name)
        else:
            rows = _rows(work / name)
        for row in rows:
            digest.update(row + b"\n")
            kind, _, item = row.partition(b" ")
            if not item or (kind != b"needs" and kind not in _ITEMS):
                raise ValueError("invalid survey response")
            if kind == b"needs" and item not in seen:
                todo.add(item)

    for name in ("SurveyMain.lines", "SurveyRuntime.lines"):
        digest.update(name.encode() + b"\0")
        responses(name)
    if "statics" in names:
        name = "SurveyStatics.lines"
        expected = (b"needs static_item " + row for row in _rows(work / "statics"))
        if any(a != b for a, b in zip_longest(expected, _rows(work / name))):
            raise ValueError("inconsistent static requests")
        digest.update(name.encode() + b"\0")
        responses(name)

    rounds = batches = max_batch = 0
    while todo:
        digest.update(b"\0requests\0")
        remaining = len(todo)
        # Match the per-round split in assemble.sh before consuming requests.
        width = None
        if jobs is not None and batch_limit is not None:
            width = min(batch_limit, max(40, (remaining + jobs - 1) // jobs))
        expected_rows = iter(sorted(todo))
        seen.update(todo)
        todo.clear()
        next_row = next(expected_rows)
        responses_due = []
        for suffix in _suffixes():
            name = f"_{1000 + rounds}_{suffix}"
            if name not in pending_files:
                raise ValueError("missing request batch")
            pending_files.remove(name)
            size = 0
            for row in _rows(work / name):
                if row != next_row:
                    raise ValueError("unexpected survey request")
                digest.update(row + b"\n")
                next_row = next(expected_rows, None)
                size += 1
            if not size:
                raise ValueError("empty request batch")
            if width is not None and size != min(width, remaining):
                raise ValueError("unexpected survey batch size")
            remaining -= size
            max_batch = max(max_batch, size)
            responses_due.append("Survey" + name + ".lines")
            if next_row is None:
                break
        digest.update(b"\0responses\0")
        for name in responses_due:
            responses(name)
        batches += len(responses_due)
        rounds += 1

    if pending_files or any(_rows(work / "new")):
        raise ValueError("unconsumed survey batches or requests")
    if any(a != b for a, b in zip_longest(sorted(seen), _rows(work / "seen"))):
        raise ValueError("unexpected final request set")
    result = {"schema": 1, "status": "complete", "rounds": rounds, "batches": batches,
              "requests": len(seen), "sha256": digest.hexdigest()}
    if jobs is not None:
        result.update(schema=2, jobs=jobs, batch_limit=batch_limit, max_batch=max_batch)
    if raw_results:
        result.update(schema=3, raw_files=batches + 2)
    return result


def main() -> int:
    args = sys.argv[1:]
    planned = "--jobs" in args or "--batch-limit" in args
    raw = "--raw-results" in args
    try:
        if raw:
            if args[-1] != "--raw-results" or args.count("--raw-results") != 1:
                raise ValueError("expected a single trailing raw result option")
            args = args[:-1]
        jobs = batch_limit = None
        if planned:
            work, first, count, second, limit = args
            if (first != "--jobs" or second != "--batch-limit" or work in (first, second)
                    or not re.fullmatch(r"[1-9][0-9]{0,3}", count)
                    or not re.fullmatch(r"[1-9][0-9]{0,18}", limit)):
                raise ValueError("invalid survey plan")
            jobs, batch_limit = int(count), int(limit)
        else:
            work, = args
        if not work:
            raise ValueError("empty work path")
        result = check_survey(Path(work), jobs=jobs, batch_limit=batch_limit, raw_results=raw)
    except (MemoryError, OSError, ValueError, OverflowError):
        print(json.dumps({"schema": 3 if raw else 2 if planned else 1, "status": "invalid"}))
        return 2
    print(json.dumps(result))
    return 0


if __name__ == "__main__":
    sys.exit(main())
