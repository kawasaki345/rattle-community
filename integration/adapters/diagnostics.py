"""Rattle Community projection of a standalone AnTT file report to v1 diagnostics."""

import json
import math
from pathlib import Path
import stat
import sys


_MAX_BYTES = 8 * 1024 * 1024
_CATEGORIES = {
    "Parse": "parse",
    "Layout": "parse",
    "Scope": "scope",
    "UnboundVariable": "scope",
    "UnknownDefinition": "scope",
    "LevelScope": "scope",
    "ResourceLimit": "limit",
    "TypeMismatch": "type",
    "BoundaryMismatch": "type",
    "CannotInfer": "type",
    "ImplicitRequired": "type",
    "ImplicitNotDetermined": "type",
    "ExpectedFunction": "type",
    "ExpectedFunctionType": "type",
    "ExpectedRecord": "type",
    "ExpectedDataType": "type",
    "ExpectedType": "type",
    "ConstructorOfWrongType": "type",
    "IndexMismatch": "type",
    "FieldMismatch": "type",
}


def _rows(obj, field):
    rows = obj.get(field) if isinstance(obj, dict) else None
    if not isinstance(rows, list) or not all(isinstance(row, dict) for row in rows):
        raise ValueError("invalid report array")
    return rows


def _pair(value, minimum, maximum):
    if not (isinstance(value, list) and len(value) == 2 and
            all(type(n) is int and minimum <= n <= maximum for n in value)):
        raise ValueError("invalid coordinates")
    return value


def _diagnostic(file, item, category=None):
    if category is None:
        kind = item.get("kind")
        if not isinstance(kind, str) or not kind.strip():
            raise ValueError("missing error kind")
        category = _CATEGORIES.get(kind, "other")

    span = item.get("span")
    if not isinstance(span, dict) or span.get("file") != file or "handle" in span:
        raise ValueError("expected a local source span")
    start = _pair(span.get("start"), 1, 1_000_000)
    end = _pair(span.get("end"), 1, 1_000_000)
    lo, hi = _pair(span.get("bytes"), 0, 2**32 - 1)
    if start > end or lo > hi:
        raise ValueError("reversed span")
    return {"version": "v1", "category": category, "line": start[0], "column": start[1]}


def normalize(report: dict) -> list[dict]:
    """Extract locations only. A malformed diagnostic invalidates the entire projection."""
    if not isinstance(report, dict) or report.get("modules") != [] or "stopped" not in report:
        raise ValueError("expected a standalone file report")
    file = report.get("file")
    if not isinstance(file, str) or not file.strip() or "errors" in report:
        raise ValueError("invalid file report")

    result = []
    for decl in _rows(report, "declarations"):
        for key, category in (("goals", "hole"), ("obligations", "type"), ("errors", None)):
            for item in _rows(decl, key):
                result.append(_diagnostic(file, item, category))
    stopped = report["stopped"]
    if stopped is not None:
        if not isinstance(stopped, dict):
            raise ValueError("invalid stopping error")
        result.append(_diagnostic(file, stopped))
    return result


def _object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("duplicate key")
    return obj


def _number(text):
    number = float(text)
    if not math.isfinite(number):
        raise ValueError("nonfinite number")
    return number


def read_report(path):
    """Decode one bounded regular file, rejecting duplicates and nonfinite numbers."""
    info = path.lstat()
    if not stat.S_ISREG(info.st_mode) or info.st_size > _MAX_BYTES:
        raise ValueError("expected a regular report file")
    with path.open("rb") as stream:
        data = stream.read(_MAX_BYTES + 1)
    if len(data) > _MAX_BYTES:
        raise ValueError("oversized report")
    return json.loads(data.decode("utf-8"), object_pairs_hook=_object,
                      parse_constant=_number, parse_float=_number)


def main(argv=None):
    try:
        # Never echo command arguments, even in usage errors.
        path, = sys.argv[1:] if argv is None else argv
        result = normalize(read_report(Path(path)))
    except (OSError, ValueError, RecursionError, OverflowError):
        print('{"error": "report rejected"}', file=sys.stderr)
        return 2
    print(json.dumps(result))
    return 0


if __name__ == "__main__":
    sys.exit(main())
