"""Check a stationary Stage 0 MIR inventory against its manifest. No checker is run."""

import json
from pathlib import Path
import re
import stat
import sys

from app.bootstrap_artifacts import _kind


_IMPORTS = Path(__file__).resolve().parents[1] / "rattle/reference/stage0/imports"
_COUNT = re.compile(rb"record \{failures = \[\]; count = (0|[1-9][0-9]*);")
_CONS = "∷".encode()


def _read(path: Path, size: int = -1) -> bytes:
    if _kind(path) != stat.S_IFREG:
        raise ValueError("expected a regular file")
    with path.open("rb") as stream:
        return stream.read(size)


def _cuts(data: bytes) -> list[int]:
    data = data.strip()
    if data.startswith(b"(") and data.endswith(b")"):
        data = data[1:-1]
    words = data.split()
    if not words or words[-1] != b"[]" or len(words) % 2 != 1:
        raise ValueError("invalid endpoints")
    cuts = [0]
    for i in range(0, len(words) - 1, 2):
        if words[i + 1] != _CONS or not re.fullmatch(rb"0|[1-9][0-9]*", words[i]):
            raise ValueError("invalid endpoint")
        # The planner may emit one leading zero. It never starts a second job.
        if i == 0 and words[i] == b"0":
            continue
        end = int(words[i])
        if end <= cuts[-1]:
            raise ValueError("unordered endpoints")
        cuts.append(end)
    if len(cuts) == 1:
        raise ValueError("empty plan")
    return cuts


def _start(work: Path, name: str, files: set[str], limit: int, header: bytes) -> int:
    whole = work / f"Crate_{name}"
    halves = [work / f"{side}Crate_{name}" for side in ("Left", "Right")]
    paths = [path for path in [whole, *halves] if path.name in files]
    if paths != [whole] and paths != halves:
        raise ValueError("incomplete or ambiguous crate layout")
    if paths == halves:
        join = ("from RattleStage0.Split use left_table, right_table, join_table\n"
                f"from Build.LeftCrate_{name} use value as LeftCrate_{name}\n"
                f"from Build.RightCrate_{name} use value as RightCrate_{name}\n"
                f"abbrev pub value : Named\nvalue = join_table LeftCrate_{name} RightCrate_{name}\n")
        if _read(work / "src" / f"Crate_{name}.antt") != header + join.encode():
            raise ValueError("inconsistent crate join")
    starts = set()
    for path in paths:
        match = _COUNT.match(_read(path, limit))
        if not match:
            raise ValueError("invalid crate header")
        starts.add(int(match[1]))
    if len(starts) != 1:
        raise ValueError("inconsistent split counts")
    return starts.pop()


def _check_leaf(work: Path, header: bytes, name: str, start: int, end: int) -> None:
    src = work / "src"
    step = (f"from Build.Seen_{name} use value as Seen_{name}\n"
            f"abbrev pub value : Translated\nvalue = translate_batch Seen_{name} {start} {end}\n")
    if _read(src / f"StepMir{start}.antt") != header + step.encode():
        raise ValueError("step differs from the plan")
    raw = _read(work / f"Mir{start}")
    if (not raw.startswith(b"record {failures = [];") or not raw.rstrip().endswith(b"}")
            or b"\0" in raw):
        raise ValueError("invalid translation header")
    # Mirror the Translated renderer in stage0.sh, one range at a time.
    value = re.sub(rb" \{s = [^{}\n]*\}", b"", raw).replace(b"\n", b"")
    expected = header + b"abbrev pub value : Translated\nvalue = " + value + b"\n"
    if _read(src / f"Mir{start}.antt") != expected:
        raise ValueError("translation differs from its module")


def _check_groups(src: Path, header: bytes, cuts: list[int],
                  starts: dict[int, str], width: int) -> set[str]:
    """Reconstruct a fresh dispatch. Groups stop at crate boundaries."""
    planned = set()
    name = starts[0]
    pending = []
    for first, last in zip(cuts, cuts[1:]):
        name = starts.get(first, name)
        pending.append((first, last))
        if len(pending) < width and last not in starts and last != cuts[-1]:
            continue
        if len(pending) > 1:
            filename = f"StepTogether{pending[0][0]}.antt"
            terms = "".join(f"translate_batch Seen_{name} {a} {b} ∷ " for a, b in pending)
            step = (f"from Build.Seen_{name} use value as Seen_{name}\n"
                    f"abbrev pub value : List Translated\nvalue = {terms}[]\n")
            expected = header + step.encode()
            if _read(src / filename, len(expected) + 1) != expected:
                raise ValueError("group differs from the plan")
            planned.add(filename)
        pending.clear()
    return planned


def inspect_ranges(work: Path, manifest: Path, *, group_width: int | None = None) -> dict:
    """Require all leaves and optionally the group modules of a fresh dispatch."""
    if group_width is not None and (type(group_width) is not int or group_width not in (1, 2, 4)):
        raise ValueError("invalid group width")
    src = work / "src"
    if _kind(work) != stat.S_IFDIR or _kind(src) != stat.S_IFDIR:
        raise ValueError("expected a project")
    header = _read(_IMPORTS)
    if not header.endswith(b"\n"):
        raise ValueError("missing import header")
    cuts = _cuts(_read(work / "Ends"))
    positions = set(cuts[:-1])
    files = {p.name for p in work.iterdir()}
    starts = {}
    names = set()
    previous = -1
    for line in _read(manifest).splitlines():
        fields = line.split()
        if len(fields) < 2 or not re.fullmatch(rb"[A-Za-z_][A-Za-z_0-9]*", fields[0]):
            raise ValueError("invalid manifest entry")
        name = fields[0].decode("ascii")
        start = _start(work, name, files, len(str(cuts[-1])) + 64, header)
        if start not in positions or start <= previous or name in names:
            raise ValueError("invalid crate boundary")
        previous = start
        names.add(name)
        starts[start] = name
    if 0 not in starts:
        raise ValueError("missing first crate")

    every = _read(src / "Every.antt").splitlines()
    imports = [f"from Build.Crate_{c} use value as Crate_{c}".encode() for c in starts.values()]
    if [line for line in every if line.startswith(b"from Build.")] != imports:
        raise ValueError("manifest differs from Every")
    planned = {f"{prefix}Mir{i}.antt" for i in positions for prefix in ("", "Step")}
    if {f for f in files if re.fullmatch(r"Mir[0-9]+", f)} != {f"Mir{i}" for i in positions}:
        raise ValueError("unexpected raw range set")
    prefixes = ("Mir", "StepMir")
    if group_width is not None:
        groups = _check_groups(src, header, cuts, starts, group_width)
        planned.update(groups)
        prefixes += ("Together", "StepTogether")
    actual = {p.name for p in src.iterdir()
              if p.name.startswith(prefixes) and p.name.endswith(".antt")}
    if actual != planned:
        raise ValueError("unexpected module set")
    index = _read(src / "Lib.antt")
    if not index.endswith(b"\n"):
        raise ValueError("incomplete module index")
    registered = tuple(prefix.encode() for prefix in prefixes)
    for row in index[:-1].split(b"\n"):
        if not re.fullmatch(rb"pub mod [^\s\x00]+", row):
            raise ValueError("invalid module index")
        module = row[8:]
        if module.startswith(registered):
            filename = module.decode("ascii") + ".antt"
            if filename not in planned:
                raise ValueError("extra registration")
            planned.remove(filename)
    if planned:
        raise ValueError("missing registration")
    name = starts[0]
    for first, last in zip(cuts, cuts[1:]):
        name = starts.get(first, name)
        _check_leaf(work, header, name, first, last)
    result = {"schema": 1, "status": "consistent", "crates": len(starts),
              "ranges": len(positions), "end": cuts[-1]}
    if group_width is not None:
        result.update(schema=2, group_width=group_width, groups=len(groups))
    return result


def main() -> int:
    args = sys.argv[1:]
    grouped = "--group-width" in args
    try:
        if grouped:
            work, manifest, option, value = args
            if option != "--group-width" or value not in ("1", "2", "4") or args.count(option) != 1:
                raise ValueError("expected WORK MANIFEST --group-width 1|2|4")
            width = int(value)
        else:
            work, manifest = args
            width = None
        if not work or not manifest:
            raise ValueError("empty argument")
        report = json.dumps(inspect_ranges(Path(work), Path(manifest), group_width=width))
    except (OSError, ValueError, OverflowError):
        print(json.dumps({"schema": 2 if grouped else 1, "status": "invalid"}))
        return 2
    print(report)
    return 0


if __name__ == "__main__":
    sys.exit(main())
