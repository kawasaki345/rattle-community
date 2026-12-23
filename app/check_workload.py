"""Compare trusted AnTT checkers on the pinned public core workload."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parents[1]
WORKLOAD = ROOT / "antt/bench/workload"
# F4, upstream 3237c1496. Review the source and every changed column before repinning.
INPUT = "4c3d2c702eb2ff50fd88d73702b3f7a8bc91fd563f2adfb66340f15f58c9ae4d"
EXPECTED = "3a5782c848fa4dfd98d8b163d6f8f4d384c0da45c2eaf69af1c6dda99baafac3"
COLUMNS = ("name", "kind", "micros", "steps", "interface_reads", "body_reads",
           "interfaces", "bodies", "peak_store_bytes", "store_census")


def digest(path):
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1048576), b""):
            h.update(chunk)
    return h.hexdigest()


def assemble(root):
    shutil.copyfile(WORKLOAD / "assemble.py", root / "assemble.py")
    for name in ("Path", "GroupoidLaws", "Nat", "HLevels", "List"):
        filename = f"{name}.core.antt"
        source = WORKLOAD / filename
        # A Windows checkout may store exactly these five Git links as text.
        vendor = "cubical" if name == "HLevels" else "redtt"
        link = f"../../third_party/{vendor}/bench/workload/{filename}"
        if not source.is_symlink() and source.read_bytes() == link.encode():
            source = WORKLOAD / link
        shutil.copyfile(source, root / filename)
    for args in ([], ["--check"]):
        subprocess.run([sys.executable, "-B", "-X", "utf8", "assemble.py", *args], cwd=root,
                       capture_output=True, check=True, timeout=30)
    source = root / "All.core.antt"
    if os.linesep != "\n":
        source.write_bytes(source.read_bytes().replace(b"\r\n", b"\n"))
    return source


def fingerprint(raw):
    lines = raw.decode("utf-8").splitlines()
    if len(lines) != 235 or lines[0].split("\t") != list(COLUMNS):
        raise ValueError("unexpected timing table")
    stable = []
    names = set()
    steps = 0
    for line in lines[1:]:
        fields = line.split("\t")
        if (len(fields) != len(COLUMNS) or not fields[0] or fields[0] in names
                or fields[1] not in ("def", "data", "record")
                or any(not re.fullmatch("[0-9]+", fields[i]) for i in (2, 3, 4, 5, 8))):
            raise ValueError("invalid timing row")
        names.add(fields[0])
        steps += int(fields[3])
        stable.append(fields[:2] + fields[3:])
    payload = json.dumps(stable, ensure_ascii=False, separators=(",", ":")).encode()
    return hashlib.sha256(payload).hexdigest(), steps


def compare(root, builds):
    if not builds or any(not binary.is_file() for _, binary in builds):
        raise ValueError("expected regular checker files")
    source = assemble(root)
    if digest(source) != INPUT:
        raise ValueError("workload changed")
    runs = []
    for label, binary in builds:
        binary_hash = digest(binary)
        for jobs in (1, 4):
            env = {**os.environ, "ANTT_CACHE_DIR": str(root / f"cache-{label}-{jobs}")}
            started = time.perf_counter_ns()
            proc = subprocess.run(
                [binary, "check", "--timings", "-j", str(jobs), source.name],
                cwd=root, env=env, stdin=subprocess.DEVNULL, timeout=90,
                capture_output=True, check=True,
            )
            elapsed = round((time.perf_counter_ns() - started) / 1e6, 3)
            if digest(source) != INPUT:
                raise ValueError("changed input")
            fingerprint_sha, steps = fingerprint(proc.stdout)
            rss = re.search(rb"peak RSS ([0-9]+) MB\b", proc.stderr)
            runs.append(dict(build=label, binary_sha256=binary_hash, jobs=jobs,
                             rows_sha256=fingerprint_sha, items=234, steps=steps,
                             wall_ms=elapsed, peak_rss_mb=int(rss[1]) if rss else None))
        if digest(binary) != binary_hash:
            raise ValueError("changed binary")
    ok = all(r["rows_sha256"] == EXPECTED for r in runs)
    return dict(status="match" if ok else "drift", input_sha256=INPUT,
                expected_sha256=EXPECTED, runs=runs)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--antt", type=Path, default=ROOT / "antt/target/debug/antt")
    parser.add_argument("--baseline", type=Path, help="optional second trusted executable")
    args = parser.parse_args(argv)
    try:
        builds = [("candidate", args.antt.resolve(strict=True))]
        if args.baseline:
            builds.append(("baseline", args.baseline.resolve(strict=True)))
        with tempfile.TemporaryDirectory() as tmp:
            report = compare(Path(tmp), builds)
    except (OSError, ValueError, RuntimeError, subprocess.SubprocessError):
        print(json.dumps({"version": 1, "status": "error"}))
        return 2
    print(json.dumps({"version": 1, **report}, sort_keys=True))
    return int(report["status"] != "match")


if __name__ == "__main__":
    sys.exit(main())
