"""Reconstruct survey requests from a trusted, stationary assembly directory."""

from hashlib import sha256
from itertools import product, zip_longest
import json
from pathlib import Path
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


def check_survey(work: Path) -> dict:
    """Check round coverage and hash ordered rows independently of batch sizes."""
    if _kind(work) != stat.S_IFDIR:
        raise ValueError("expected an assembly directory")
    names = {p.name for p in work.iterdir()}
    pending_files = {name for name in names if name.startswith("_") or
                     (name.startswith("Survey") and name.endswith(".lines"))}
    seen: set[bytes] = set()
    todo: set[bytes] = set()
    digest = sha256()

    def responses(name: str) -> None:
        if name not in pending_files:
            raise ValueError("missing survey response")
        pending_files.remove(name)
        for row in _rows(work / name):
            digest.update(row + b"\n")
            kind, _, item = row.partition(b" ")
            if not item or kind not in (b"needs", b"code", b"stub", b"missing",
                                       b"constant", b"data", b"zeros", b"local"):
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

    rounds = batches = 0
    while todo:
        digest.update(b"\0requests\0")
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
            empty = True
            for row in _rows(work / name):
                if row != next_row:
                    raise ValueError("unexpected survey request")
                digest.update(row + b"\n")
                next_row = next(expected_rows, None)
                empty = False
            if empty:
                raise ValueError("empty request batch")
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
    return {"schema": 1, "status": "complete", "rounds": rounds, "batches": batches,
            "requests": len(seen), "sha256": digest.hexdigest()}


def main() -> int:
    try:
        work, = sys.argv[1:]
        if not work:
            raise ValueError("empty work path")
        result = check_survey(Path(work))
    except (MemoryError, OSError, ValueError, OverflowError):
        print(json.dumps({"schema": 1, "status": "invalid"}))
        return 2
    print(json.dumps(result))
    return 0


if __name__ == "__main__":
    sys.exit(main())
