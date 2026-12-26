"""Compare artifacts from a trusted, stationary local bootstrap tree."""

from contextlib import ExitStack
import hashlib
from pathlib import Path
import stat


_CHUNK = 1 << 20


def _kind(path: Path) -> int:
    info = path.lstat()
    kind = stat.S_IFMT(info.st_mode)
    if (kind not in (stat.S_IFDIR, stat.S_IFREG)
            or getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT):
        raise ValueError("unexpected link or special file")
    return kind


def _entries(root: Path) -> dict[str, int]:
    if _kind(root) != stat.S_IFDIR:
        raise ValueError("expected stage directory")
    entries = {}
    pending = [root]
    while pending:
        for path in pending.pop().iterdir():
            kind = _kind(path)
            entries[path.relative_to(root).as_posix()] = kind
            if kind == stat.S_IFDIR:
                pending.append(path)
    return entries


def compare(build: Path, digest: str) -> int:
    """Check both stage trees and the installed compiler, counting files per stage."""
    if _kind(build) != stat.S_IFDIR:
        raise ValueError("expected build directory")
    left, right = build / "stage4", build / "stage5"
    entries = _entries(left)
    if entries != _entries(right):
        raise ValueError("stage entries differ")

    installed = build / "rattle"
    if (entries.get("rattle") != stat.S_IFREG or _kind(installed) != stat.S_IFREG
            or not installed.stat().st_size):
        raise ValueError("missing or empty compiler")

    compiler = hashlib.sha256()
    count = 0
    for name, kind in entries.items():
        if kind == stat.S_IFDIR:
            continue
        with ExitStack() as stack:
            source = stack.enter_context((left / name).open("rb"))
            copies = [stack.enter_context((right / name).open("rb"))]
            if name == "rattle":
                copies.append(stack.enter_context(installed.open("rb")))
            while True:
                chunk = source.read(_CHUNK)
                if any(copy.read(_CHUNK) != chunk for copy in copies):
                    raise ValueError("artifact bytes differ")
                if not chunk:
                    break
                if name == "rattle":
                    compiler.update(chunk)
        count += 1
    if compiler.hexdigest() != digest:
        raise ValueError("compiler digest mismatch")
    return count
