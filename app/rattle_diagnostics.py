"""Extract only primary positions from complete Rattle frontend stderr.

Run python -B -m app.rattle_diagnostics FILE with a trusted UTF-8 capture.
Successful conversion says nothing about compilation or proof checking.
"""

import json
from pathlib import Path
import re
import stat
import sys


_MAX_BYTES = 8 * 1024 * 1024
_MAX_ERRORS = 100  # limits::MAX_PRINTED_ERRORS
_LOCATION = re.compile(r"([^:]+):([1-9][0-9]{0,9}):([1-9][0-9]{0,9})")
# contracts/names.rt supplies this continuation only for known imports.
_IMPORT_ADVICE = {
    f"error: `{name}` is not in scope{suffix}":
        f"    import it by `from {module} use {name}`, which source puts in `ghost {{ .. }};`"
    for module, names in (
        ("native.List", ("get_elem?", "replicate", "set")),
        ("std.List", ("map",)),
        ("std.Option", ("none", "some")),
        ("Prim.Native.Nat", ("suc",)),
    )
    for name in names
    for suffix in (
        ("", f"; did you mean `{name.capitalize()}`?") if module == "std.Option" else ("",)
    )
}
_NOTES = (
    "note: in the macro call at ",
    "note: the borrow is at ",
    "note: the move is at ",
    "note: you may mean ",
    "note: the value is at ",
)


def _excerpt(lines, index, note=""):
    """Validate the four lines emitted by compiler/cli/src/render.rt."""
    if index + 4 > len(lines):
        raise ValueError("missing excerpt")
    header, gutter, source, marker = lines[index:index + 4]
    prefix = note or (" " * (len(gutter) - 2) + "--> ")
    match = _LOCATION.fullmatch(header, len(prefix))
    if not header.startswith(prefix) or not match:
        raise ValueError("invalid location")
    path, number, column = match.groups()
    line, col = int(number), int(column)
    margin = " " * len(number) + " |"
    if (path != path.strip() or gutter != margin
            or not source.startswith(number + " | ") or not marker.startswith(margin + " ")):
        raise ValueError("invalid excerpt")

    # SourceFile.column counts Unicode characters. Even an empty span gets a caret.
    body = source[len(number) + 3:]
    # Each preceding line costs at least one LF. render.rt preserves the
    # byte length of controls, and limits::MAX_FILE_BYTES is u32::MAX.
    if line - 1 + len(body.encode("utf-8")) > 2**32 - 1:
        raise ValueError("excerpt outside source file limit")
    width = len(body)
    underline = marker[len(margin) + 1:]
    carets = underline.lstrip(" ")
    if (col > width + 1 or len(underline) - len(carets) != col - 1
            or not re.fullmatch(r"\^+", carets) or len(carets) > max(1, width - col + 1)):
        raise ValueError("invalid underline")
    return {"line": line, "column": col}


def _check_suggestions(heading, text):
    # driver/src/macros.rt and resolve/src/names/paths.rt restrict import
    # notes to three paths for an unknown name starting with ASCII A-Z.
    match = re.fullmatch(r"error: nothing named `([A-Z][^:`\s]*)` is in scope", heading)
    if not match or not text.startswith("`") or not text.endswith("`"):
        raise ValueError("invalid suggestion")
    paths = text[1:-1].split("` or `", 3)
    if len(paths) > 3 or len(paths) != len(set(paths)):
        raise ValueError("invalid suggestion count")
    for path in paths:
        # Check separators without a backtracking frame per path segment.
        if (not path.endswith("::" + match[1]) or path.startswith(":")
                or re.search(r"[`\s]|:::|(?<!:):(?!:)", path)):
            raise ValueError("invalid import path")


def _primary(block):
    lines = block.split("\n")
    if not lines[0].startswith("error: ") or not lines[0][7:].strip():
        raise ValueError("expected error")
    primary = _excerpt(lines, 1)
    if len(lines) == 6 and _IMPORT_ADVICE.get(lines[0]) == lines[5]:
        return primary
    index = 5
    # Only macro expansions can repeat. Other notes occur at most once, in order.
    for note in _NOTES:
        while index < len(lines) and lines[index].startswith(note):
            if note == "note: you may mean ":
                _check_suggestions(lines[0], lines[index][len(note):])
                index += 1
            else:
                _excerpt(lines, index, note)
                index += 4
            if note != _NOTES[0]:
                break
    if index != len(lines):
        raise ValueError("unexpected diagnostic text")
    return primary


def is_import_heading(heading: str) -> bool:
    """Recognize missing contract names for which the compiler offers an import."""
    return heading in _IMPORT_ADVICE


def project(text: str, record) -> list:
    """Build one record per validated error from its heading and primary position."""
    if not isinstance(text, str) or len(text) > _MAX_BYTES or len(text.encode()) > _MAX_BYTES:
        raise ValueError("invalid input")
    if "\r\n" in text:
        if text.count("\r\n") != text.count("\n"):
            raise ValueError("mixed line endings")
        text = text.replace("\r\n", "\n")
    if re.search(r"[\x00-\x09\x0b-\x1f\x7f-\x9f]", text):
        raise ValueError("unexpected control")
    *blocks, footer = text.split("\n\n", _MAX_ERRORS + 1)
    count = len(blocks)
    noun = "error" if count == 1 else "errors"
    if not 1 <= count <= _MAX_ERRORS or footer != f"found {count} {noun}\n":
        raise ValueError("incomplete compiler diagnostics")
    return [record(block.partition("\n")[0], _primary(block)) for block in blocks]


def parse(text: str) -> dict:
    """Return counts and one-based positions in display order or raise ValueError."""
    positions = project(text, lambda _, position: position)
    return {"count": len(positions), "diagnostics": positions}


def main(convert=parse):
    try:
        filename, = sys.argv[1:]
        path = Path(filename)
        if not stat.S_ISREG(path.lstat().st_mode):
            raise ValueError("expected a regular file")
        with path.open("rb") as stream:
            report = convert(stream.read(_MAX_BYTES + 1).decode("utf-8"))
    except (OSError, ValueError, OverflowError):
        print('{"error": "invalid compiler diagnostics"}', file=sys.stderr)
        return 2
    print(json.dumps(report))
    return 0


if __name__ == "__main__":
    sys.exit(main())
