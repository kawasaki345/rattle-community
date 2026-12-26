"""Count listed goals in a local Rattle theorem error report.

A valid report describes a checker failure. Its counts are not a proof verdict.
"""

import json
from pathlib import Path
import stat
import sys

from jsonschema import Draft202012Validator


_MAX_BYTES = 8 * 1024 * 1024
_SCHEMA = Path(__file__).with_name("schemas") / "theorem-goals-v1.json"


def _record(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("duplicate key")
    return result


def _invalid_number(_):
    raise ValueError("expected integer")


def _integer(text):
    # Compiler counts and source positions are at most 64 bits wide.
    if len(text) > 20 or int(text) >= 1 << 64:
        raise ValueError("out of range")
    return int(text)


def summarize(raw_bytes: bytes) -> dict:
    """Validate one complete capture and return aggregate counts without names."""
    if not isinstance(raw_bytes, bytes) or len(raw_bytes) > _MAX_BYTES:
        raise ValueError("invalid capture")
    try:
        report = json.loads(
            raw_bytes.decode("utf-8"), object_pairs_hook=_record,
            parse_float=_invalid_number, parse_constant=_invalid_number, parse_int=_integer,
        )
    except (ValueError, RecursionError):
        raise ValueError("invalid report JSON") from None

    schema = json.loads(_SCHEMA.read_text(encoding="utf-8"))
    try:
        valid = Draft202012Validator(schema).is_valid(report)
    except RecursionError:
        raise ValueError("invalid report format") from None
    if not valid:
        raise ValueError("invalid report format")
    groups = report["groups"]
    if len(groups) > report["error_count"]:
        raise ValueError("more groups than errors")

    counts = {"unanswered": 0, "tactic_failed": 0}
    without_line = 0
    for group in groups:
        # JSON escapes can represent lone surrogates that a Rattle string cannot.
        group["function"].encode("utf-8")
        counts[group["kind"]] += len(group["goals"])
        for goal in group["goals"]:
            goal["name"].encode("utf-8")
            without_line += goal["line"] is None
    return {
        "schema": 1,
        "error_count": report["error_count"],
        "groups": len(groups),
        "unanswered_listed": counts["unanswered"],
        "tactic_failed": counts["tactic_failed"],
        "without_line": without_line,
    }


def main():
    try:
        filename, = sys.argv[1:]
        path = Path(filename)
        if not stat.S_ISREG(path.lstat().st_mode):
            raise ValueError("expected regular file")
        with path.open("rb") as stream:
            counts = summarize(stream.read(_MAX_BYTES + 1))
    except (OSError, ValueError, RecursionError):
        print('{"error": "invalid theorem report"}', file=sys.stderr)
        return 2
    print(json.dumps(counts))
    return 0


if __name__ == "__main__":
    sys.exit(main())
