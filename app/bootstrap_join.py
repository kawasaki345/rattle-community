"""Compare trusted two-, five-, six-, seven- or ten-way Named projections with an existing whole normal form.

The inputs are stationary, single-line AnTT prints. This checks byte equality,
not the meaning of expressions in the tree or the origin of the projections.
"""

from collections.abc import Callable, Iterator
from contextlib import ExitStack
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
        yield from _child(right, b)

    right.seek(b.indexes)
    for piece in _chunks(left, a.indexes, a.size):
        if right.read(len(piece)) != piece:
            raise ValueError("inconsistent indexes")
        yield piece
    if right.read(1):
        raise ValueError("extra index data")


# In Split.without_indexes the limit and effort records survive. The rest
# is the canonical no_items print, including the default earlier item.
_SETTINGS = re.compile(
    rb"limits = record \{max_type_depth = (?:0|[1-9][0-9]*)\}; "
    rb"effort = record \{search_depth = (?:0|[1-9][0-9]*); "
    rb"max_macro_depth = (?:0|[1-9][0-9]*)\}; "
)
_NO_ITEMS = (
    "count = 0; table = empty; earlier = λ x'. record {id = 0; name = []; parent = 0; "
    "crate = 0; address = []; blocks = []; visibility = []; attributes = []; uses = []; "
    "defines = none; is_extern = false; is_unsafe = false; is_async = false; "
    "is_rust = false; is_const = false; is_final = false; syntax = A.malformed "
    "{s = A.declaration}; bindings = []; globs = []; dependencies = []; tier = 0; "
    "generics = record {parameters = []; inherited = 0; bounds = []; levels = []}; "
    "kind = RattleReference.Names.Items.a_module}; roots = []; definers = []; "
    "children = empty; names = empty; langs = empty; impls = empty; heads = empty}}\n"
).encode()


def _child(source: BinaryIO, table: _Table, odd: Iterator[bytes] | None = None) -> Iterator[bytes]:
    if table.empty:
        yield _HOLE
        return
    stop = table.indexes
    if odd is not None:
        stop -= len(_HOLE)
        source.seek(stop)
        if source.read(len(_HOLE)) != _HOLE:
            raise ValueError("missing odd child placeholder")
    yield b" ("
    yield from _chunks(source, len(table.header), stop)
    if odd is not None:
        yield from odd
    yield b")"


def _paired_child(head: BinaryIO, table: _Table, tail: BinaryIO, other: _Table,
                  odd: Iterator[bytes]) -> Iterator[bytes]:
    """Fill the even child's odd slot, then the root's odd slot."""
    if table.empty:
        yield _HOLE
        return
    inner = b" empty) empty"
    head.seek(table.indexes - len(inner))
    suffix = head.read(len(inner))
    yield b" ("
    if suffix == inner:
        yield from _chunks(head, len(table.header), table.indexes - len(inner))
        yield from _child(tail, other)
        yield b")"
    elif suffix.endswith(b" empty empty") and other.empty:
        yield from _chunks(head, len(table.header), table.indexes - len(_HOLE))
    else:
        raise ValueError("invalid even child")
    yield from odd
    yield b")"


def _parts(header: BinaryIO, first: BinaryIO, second: BinaryIO,
           third: BinaryIO, fourth: BinaryIO, right_fourth: BinaryIO | None = None,
           first_tail: BinaryIO | None = None, *extra: BinaryIO) -> Iterator[bytes]:
    h = _table(header)
    if not h.empty:
        raise ValueError("expected an empty header trie")
    header.seek(h.indexes + len(_INDEX))
    settings = _SETTINGS.match(header.read(256))
    if not settings:
        raise ValueError("missing index settings")
    indexes = _INDEX + settings[0] + _NO_ITEMS
    parts = (first, second, third, fourth)
    if right_fourth is not None:
        parts += (right_fourth,)
    if first_tail is not None:
        parts += (first_tail,)
    parts += extra
    tables = tuple(map(_table, parts))
    a, b, c, d = tables[:4]
    for source, table in zip(parts, tables):
        source.seek(table.indexes)
        if table.header != h.header or source.read(len(indexes) + 1) != indexes:
            raise ValueError("inconsistent projection")

    # join_six supplies the last quarter as two tables. Check even when
    # a missing root or third part would bypass rendering that quarter.
    last = None
    if right_fourth is not None:
        if d.empty and not tables[4].empty:
            raise ValueError("missing fourth part root")
        last = _child(right_fourth, tables[4])

    # join_ten adds three tails. Check missing roots eagerly because
    # _child and _paired_child skip their descendants for an empty tree.
    second_odd = None
    if extra:
        right_second, tail_third, tail_left_fourth = extra
        r, t, u = tables[6:]
        if (b.empty and not r.empty) or (c.empty and not t.empty) or (d.empty and not u.empty):
            raise ValueError("missing projection root")
        second_odd = _child(right_second, r)
        fourth_child = _paired_child(fourth, d, tail_left_fourth, u, last)
        odd_child = _paired_child(third, c, tail_third, t, fourth_child)
    else:
        odd_child = _child(third, c, _child(fourth, d, last))

    # join_seven splits the even grandchild. A nonempty tail always
    # needs all three ancestors, even if no other quarter has data.
    inner = b" empty) empty"
    deep = b" empty)" + inner
    first.seek(a.indexes - len(deep))
    suffix = first.read(len(deep))
    if first_tail is not None and not tables[5].empty and (a.empty or suffix != deep):
        raise ValueError("missing first part ancestor")

    # The first part carries the root and its even child. The odd child
    # of each is an empty placeholder. Replace the inner one first.
    if a.empty:
        if not (b.empty and c.empty and d.empty):
            raise ValueError("missing root")
        yield from _chunks(first, 0, a.indexes)
    else:
        if suffix.endswith(inner):
            if first_tail is None:
                yield from _chunks(first, 0, a.indexes - len(inner))
            elif suffix == deep:
                yield from _chunks(first, 0, a.indexes - len(deep))
                yield from _child(first_tail, tables[5])
                yield b")"
            elif suffix.endswith(b" empty" + inner):
                yield from _chunks(first, 0, a.indexes - len(inner))
            else:
                raise ValueError("invalid even grandchild")
            yield from _child(second, b, second_odd)
            yield b")"
        elif suffix.endswith(b" empty empty") and b.empty:
            yield from _chunks(first, 0, a.indexes - len(_HOLE))
        else:
            raise ValueError("invalid even child")
        if c.empty and not d.empty:
            raise ValueError("missing odd child")
        yield from odd_child
    yield from _chunks(header, h.indexes, h.size)


def _compare(whole: Path, sources: tuple[Path, ...],
             reconstruct: Callable[..., Iterator[bytes]]) -> dict:
    if any(_kind(path) != stat.S_IFREG for path in (whole, *sources)):
        raise ValueError("expected regular files")
    digest = hashlib.sha256()
    size = 0
    with ExitStack() as stack:
        expected = stack.enter_context(whole.open("rb"))
        streams = [stack.enter_context(path.open("rb")) for path in sources]
        for piece in reconstruct(*streams):
            if expected.read(len(piece)) != piece:
                raise ValueError("joined bytes differ")
            digest.update(piece)
            size += len(piece)
        if expected.read(1):
            raise ValueError("extra bytes in whole result")
    return {"schema": 1, "status": "equal", "bytes": size, "sha256": digest.hexdigest()}


def compare_join(whole: Path, left: Path, right: Path) -> dict:
    return _compare(whole, (left, right), _joined)


def compare_parts(whole: Path, header: Path, first: Path, second: Path,
                  third: Path, fourth: Path) -> dict:
    return _compare(whole, (header, first, second, third, fourth), _parts)


def compare_six(whole: Path, header: Path, first: Path, second: Path,
                third: Path, left_fourth: Path, right_fourth: Path) -> dict:
    return _compare(whole, (header, first, second, third, left_fourth, right_fourth), _parts)


def compare_seven(whole: Path, header: Path, head: Path, tail: Path, second: Path,
                  third: Path, left_fourth: Path, right_fourth: Path) -> dict:
    return _compare(whole, (header, head, second, third, left_fourth, right_fourth, tail), _parts)


def compare_ten(whole: Path, header: Path, head_first: Path, tail_first: Path,
                left_second: Path, right_second: Path, head_third: Path, tail_third: Path,
                head_left_fourth: Path, tail_left_fourth: Path, right_fourth: Path) -> dict:
    # Keep the first six slots in the same order as compare_seven.
    sources = (header, head_first, left_second, head_third, head_left_fourth, right_fourth,
               tail_first, right_second, tail_third, tail_left_fourth)
    return _compare(whole, sources, _parts)


def main() -> int:
    try:
        args = sys.argv[1:]
        if len(args) == 12 and args[0] == "--ten":
            result = compare_ten(*map(Path, args[1:]))
        elif len(args) == 9 and args[0] == "--seven":
            result = compare_seven(*map(Path, args[1:]))
        elif len(args) == 8 and args[0] == "--six":
            result = compare_six(*map(Path, args[1:]))
        elif len(args) == 7 and args[0] == "--parts":
            result = compare_parts(*map(Path, args[1:]))
        else:
            whole, left, right = args
            result = compare_join(Path(whole), Path(left), Path(right))
    except (OSError, ValueError, OverflowError):
        print(json.dumps({"schema": 1, "status": "invalid"}))
        return 2
    print(json.dumps(result))
    return 0


if __name__ == "__main__":
    sys.exit(main())
