"""Read memory counters for one trusted, isolated Linux bootstrap session."""

from pathlib import Path


_KINDS = {name.encode(): name for name in ("cargo", "rustc", "antt", "bootstrap", "rattle")}


def _number(raw: bytes) -> int:
    if len(raw) > 20 or not raw.isdigit() or int(raw) >= 1 << 64:
        raise ValueError("invalid process counter")
    return int(raw)


def _stat(directory: Path) -> tuple[int, int, bytes, bytes]:
    # The comm in field 2 can itself contain spaces, newlines and parentheses.
    pid, opening, rest = (directory / "stat").read_bytes().partition(b" (")
    comm, closing, tail = rest.rpartition(b") ")
    fields = tail.split()
    if (not opening or not closing or pid != directory.name.encode() or len(fields) < 20
            or len(fields[0]) != 1 or fields[0] not in b"RSDZTWtXxKWPIN"):
        raise ValueError("invalid process stat")
    # Session, start tick, state and comm (fields 6, 22, 3 and 2).
    return _number(fields[3]), _number(fields[19]), fields[0], comm


def session(proc: Path, pid: int) -> int:
    """Return the start tick of a live session leader."""
    if type(pid) is not int or pid <= 0:
        raise ValueError("expected a positive PID")
    sid, start, state, _ = _stat(proc / str(pid))
    if sid != pid or state in b"ZXx":
        raise ValueError("expected a live session leader")
    return start


def _memory(status: bytes) -> tuple[int, int]:
    counters = {}
    for line in status.splitlines():
        key, _, value = line.partition(b":")
        if key in (b"VmRSS", b"VmHWM"):
            count, unit = value.split()
            if key in counters or unit != b"kB":
                raise ValueError("invalid memory counter")
            counters[key] = _number(count)
    if len(counters) != 2 or counters[b"VmRSS"] > counters[b"VmHWM"]:
        raise ValueError("missing or inconsistent memory counters")
    return counters[b"VmRSS"], counters[b"VmHWM"]


def sample(proc: Path, pid: int, start: int) -> tuple[list[tuple[str, int, int]], int]:
    """Return (kind, RSS KiB, peak KiB) rows and the number of unreadable processes."""
    if type(start) is not int or session(proc, pid) != start:
        raise ValueError("session leader changed")
    rows = []
    skipped = 0
    for directory in proc.iterdir():
        if not directory.name.isascii() or not directory.name.isdecimal():
            continue
        try:
            sid, tick, state, comm = _stat(directory)
            if sid != pid or state in b"ZXx":
                continue
            try:
                status = (directory / "status").read_bytes()
            except (FileNotFoundError, ProcessLookupError):
                # A live member without status still counts as unreadable.
                # Recheck its identity before treating it as a missing sample.
                status = b""
            # Exiting workers can lose counters. Check for exit and PID reuse first.
            after_sid, after_tick, state, after_comm = _stat(directory)
            if (after_sid, after_tick) != (sid, tick) or state in b"ZXx":
                continue
            rss, peak = _memory(status)
            kind = _KINDS.get(comm, "other") if comm == after_comm else "other"
            rows.append((kind, rss, peak))
        except (FileNotFoundError, ProcessLookupError):
            continue
        except (OSError, ValueError):
            skipped += 1
    if session(proc, pid) != start:
        raise ValueError("session leader changed")
    return rows, skipped
