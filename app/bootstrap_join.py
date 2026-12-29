"""Compare trusted two-way Named projections with an existing whole normal form.

The inputs are stationary, single-line AnTT prints. This checks byte equality,
not the meaning of expressions in the tree or the origin of the projections.
"""

from collections.abc import Iterator
import hashlib
import json
from pathlib import Path
import re
import stat
import sys
from typing import BinaryIO, NamedTuple

from app.bootstrap_artifacts import _kind


_CHUNK = 65536
_HEADER = re.compile(r"record \{failures = \[\]; count = (?:0|[1-9][0-9]*); own = λ x\. ".encode())
_MARKER = b"; indexes = "
_INDEX = _MARKER + "λ x. record {".encode()
_HOLE = b" empty"


class _Table(NamedTuple):
    header: bytes
    indexes: int
    empty: bool
    size: int


def _chunks(stream: BinaryIO, start: int, stop: int) -> Iterator[bytes]:
    stream.seek(start)
    while start < stop:
        piece = stream.read(min(stop - start, _CHUNK))
        if not piece:
            raise ValueError("short read")
        start += len(piece)
        yield piece


def _table(stream: BinaryIO) -> _Table:
    size = stream.seek(0, 2)
    stream.seek(0)
    match = _HEADER.match(stream.read(128))
    if not match or size < match.end() + 5 + len(_INDEX) + 3:
        raise ValueError("invalid Named header")
    stream.seek(size - 3)
    if stream.read(3) != b"}}\n":
        raise ValueError("incomplete Named result")

    # Retain less than one marker between scans. A boundary match is
    # counted exactly once and a second marker would make the split ambiguous.
    offset = 0
    overlap = b""
    indexes = None
    for piece in _chunks(stream, offset, size - 1):
        if b"\n" in piece or b"\r" in piece or b"\0" in piece:
            raise ValueError("invalid record framing")
        window = overlap + piece
        pos = window.find(_MARKER)
        if pos >= 0:
            if indexes is not None or window.find(_MARKER, pos + 1) >= 0:
                raise ValueError("duplicate indexes")
            indexes = offset - len(overlap) + pos
        offset += len(piece)
        overlap = window[1 - len(_MARKER):]
    if indexes is None or indexes <= match.end():
        raise ValueError("missing indexes")
    stream.seek(indexes)
    if stream.read(len(_INDEX)) != _INDEX:
        raise ValueError("invalid indexes")

    stream.seek(match.end())
    length = indexes - match.end()
    first = stream.read(min(length, 7))
    if first != b"empty" and (first != b"branch " or length < len(b"branch [] empty empty")):
        raise ValueError("invalid tree")
    return _Table(match[0], indexes, first == b"empty", size)


def _joined(left: BinaryIO, right: BinaryIO) -> Iterator[bytes]:
    a, b = _table(left), _table(right)
    if a.header != b.header or (a.empty and not b.empty):
        raise ValueError("inconsistent projections")

    # take_left preserves the root (even an empty list of entries)
    # and replaces only its last child. take_right returns that child.
    if a.empty:
        yield from _chunks(left, 0, a.indexes)
    else:
        cut = a.indexes - len(_HOLE)
        left.seek(cut)
        if left.read(len(_HOLE)) != _HOLE:
            raise ValueError("missing empty right child")
        yield from _chunks(left, 0, cut)
        if b.empty:
            yield _HOLE
        else:
            yield b" ("
            yield from _chunks(right, len(b.header), b.indexes)
            yield b")"

    right.seek(b.indexes)
    for piece in _chunks(left, a.indexes, a.size):
        if right.read(len(piece)) != piece:
            raise ValueError("inconsistent indexes")
        yield piece
    if right.read(1):
        raise ValueError("extra index data")


def compare_join(whole: Path, left: Path, right: Path) -> dict:
    if any(_kind(path) != stat.S_IFREG for path in (whole, left, right)):
        raise ValueError("expected regular files")
    digest = hashlib.sha256()
    size = 0
    with whole.open("rb") as expected, left.open("rb") as a, right.open("rb") as b:
        for piece in _joined(a, b):
            if expected.read(len(piece)) != piece:
                raise ValueError("joined bytes differ")
            digest.update(piece)
            size += len(piece)
        if expected.read(1):
            raise ValueError("extra bytes in whole result")
    return {"schema": 1, "status": "equal", "bytes": size, "sha256": digest.hexdigest()}


def main() -> int:
    try:
        whole, left, right = sys.argv[1:]
        result = compare_join(Path(whole), Path(left), Path(right))
    except (OSError, ValueError, OverflowError):
        print(json.dumps({"schema": 1, "status": "invalid"}))
        return 2
    print(json.dumps(result))
    return 0


if __name__ == "__main__":
    sys.exit(main())
