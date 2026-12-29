"""Compare saved Stage 0 pieces with a program on trusted, stationary storage."""

import hashlib
import json
import os
from pathlib import Path
import re
import stat
import sys
from typing import BinaryIO, Iterator

from app.bootstrap_artifacts import _kind


_CHUNK = 64 * 1024
_SEPARATOR = " ∷ ".encode()
_MAX_WORD = (1 << 64) - 1


def _regular(path: Path) -> BinaryIO:
    if _kind(path) != stat.S_IFREG:
        raise ValueError("expected a regular file")
    return path.open("rb")


def _piece_count(work: Path) -> int:
    if _kind(work) != stat.S_IFDIR:
        raise ValueError("expected a work directory")
    with _regular(work / "Count") as source:
        data = source.read(21)
    if not re.fullmatch(rb"[1-9][0-9]{0,18}\n", data) or int(data) > (1 << 63) - 1:
        raise ValueError("invalid piece count")
    count = int(data)
    # Numbered pieces share the directory with group logs and other outputs.
    # Checking the count first also bounds the loop for a corrupt Count file.
    found = 0
    with os.scandir(work) as entries:
        for entry in entries:
            match = re.fullmatch(r"Piece([0-9]+)", entry.name)
            if match:
                number = match[1]
                if len(number) > 19 or number != str(int(number)) or int(number) >= count:
                    raise ValueError("unexpected piece index")
                found += 1
    if found != count:
        raise ValueError("unexpected number of pieces")
    return count


def _decode(source: BinaryIO) -> Iterator[bytearray]:
    prefix = source.read(6)
    if prefix == b"some [" and source.read(3) == b"]\n":
        return
    if prefix != b"some (":
        raise ValueError("invalid piece header")

    tail = b""
    seen = False
    while chunk := source.read(_CHUNK):
        fields = (tail + chunk).split(_SEPARATOR)
        # A boundary can cut through either a decimal word or its delimiter.
        tail = fields.pop()
        if len(tail) > 20 + len(_SEPARATOR) - 1:
            raise ValueError("oversized field")
        if fields:
            block = bytearray()
            for field in fields:
                if (len(field) > 20 or not field.isdigit()
                        or (field.startswith(b"0") and len(field) > 1)):
                    raise ValueError("invalid decimal word")
                value = int(field)
                if value > _MAX_WORD:
                    raise ValueError("word exceeds 64 bits")
                block.extend(value.to_bytes(8, "little"))
            seen = True
            yield block
    if not seen or tail != b"[])\n":
        raise ValueError("invalid piece ending")


def compare_pieces(work: Path, program: Path) -> dict:
    """Check byte equality in numeric order without executing the program."""
    count = _piece_count(work)
    digest = hashlib.sha256()
    size = 0
    with _regular(program) as expected:
        for index in range(count):
            with _regular(work / f"Piece{index}") as piece:
                for block in _decode(piece):
                    if expected.read(len(block)) != block:
                        raise ValueError("program differs from decoded pieces")
                    digest.update(block)
                    size += len(block)
        if expected.read(1):
            raise ValueError("extra program bytes")
    return {"schema": 1, "status": "equal", "pieces": count, "bytes": size, "sha256": digest.hexdigest()}


def main() -> int:
    try:
        work, program = sys.argv[1:]
        if not work or not program:
            raise ValueError("empty path")
        result = compare_pieces(Path(work), Path(program))
    except (OSError, ValueError, OverflowError):
        print(json.dumps({"schema": 1, "status": "invalid"}))
        return 2
    print(json.dumps(result))
    return 0


if __name__ == "__main__":
    sys.exit(main())
