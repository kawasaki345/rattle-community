"""Compare a saved Named table across two trusted, stationary Stage 0 workspaces.

Only raw results participate. This does not check their origin, their generated
modules or any proof. The two runs need not have used the same split schedule.
"""

from collections.abc import Iterator
from contextlib import ExitStack
import hashlib
from itertools import zip_longest
import json
import os
from pathlib import Path
import re
import stat
import sys

from app.bootstrap_artifacts import _kind
from app.bootstrap_join import _CHUNK, _chunks, _joined, _parts, _table


# Each tuple is in the argument order of the corresponding reconstruction
# function. In particular, _parts takes additional children after the six
# original inputs, not in the order in which Stage 0 evaluated them.
_LAYOUTS = (
    ("",),
    ("Left", "Right"),
    ("Header", "First", "Second", "Third", "Fourth"),
    ("Header", "First", "Second", "Third", "LeftFourth", "RightFourth"),
    ("Header", "HeadFirst", "Second", "Third", "LeftFourth", "RightFourth", "TailFirst"),
    ("Header", "HeadFirst", "LeftSecond", "HeadThird", "HeadLeftFourth", "RightFourth",
     "TailFirst", "RightSecond", "TailThird", "TailLeftFourth"),
)
_PREFIXES = frozenset(part for layout in _LAYOUTS for part in layout)


def _open_table(stack: ExitStack, root: Path, name: str) -> tuple[int, Iterator[bytes]]:
    # Match the spelling in the directory even on case-insensitive hosts.
    # Keep only the requested table, not every step in the work directory.
    candidates = {part + name: part for part in _PREFIXES}
    paths = {}
    with os.scandir(root) as entries:
        for entry in entries:
            if entry.name in candidates:
                path = root / entry.name
                if _kind(path) != stat.S_IFREG:
                    raise ValueError("expected a regular file")
                paths[candidates[entry.name]] = path
    for layout in _LAYOUTS:
        if paths.keys() == set(layout):
            streams = [stack.enter_context(paths[p].open("rb")) for p in layout]
            if len(streams) == 1:
                whole = streams[0]
                return 1, _chunks(whole, 0, _table(whole).size)
            if len(streams) == 2:
                return 2, _joined(*streams)
            return len(streams), _parts(*streams)
    raise ValueError("missing or mixed projections")


def _blocks(pieces: Iterator[bytes]) -> Iterator[bytes]:
    # Corresponding subtrees can cross different chunk boundaries on each side.
    pending = bytearray()
    for piece in pieces:
        pending.extend(piece)
        while len(pending) >= _CHUNK:
            yield bytes(pending[:_CHUNK])
            del pending[:_CHUNK]
    if pending:
        yield bytes(pending)


def compare_tables(left: Path, right: Path, name: str) -> dict:
    """Check one named import or finish byte for byte without saving its joined form."""
    if not re.fullmatch(r"(?:Imported|Crate)_[A-Za-z_][A-Za-z_0-9]*", name):
        raise ValueError("invalid result name")
    if _kind(left) != stat.S_IFDIR or _kind(right) != stat.S_IFDIR or left.samefile(right):
        raise ValueError("expected two distinct work directories")
    digest = hashlib.sha256()
    size = 0
    with ExitStack() as stack:
        n, a = _open_table(stack, left, name)
        m, b = _open_table(stack, right, name)
        for one, two in zip_longest(_blocks(a), _blocks(b)):
            if one is None or one != two:
                raise ValueError("different table bytes")
            digest.update(one)
            size += len(one)
    return {"schema": 1, "status": "equal", "bytes": size, "sha256": digest.hexdigest(),
            "left_parts": n, "right_parts": m}


def main() -> int:
    try:
        left, right, name = sys.argv[1:]
        result = compare_tables(Path(left), Path(right), name)
    except (OSError, ValueError, OverflowError):
        print(json.dumps({"schema": 1, "status": "invalid"}))
        return 2
    print(json.dumps(result))
    return 0


if __name__ == "__main__":
    sys.exit(main())
