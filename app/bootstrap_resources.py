"""Estimate RATTLE_BOOTSTRAP_JOBS from a read-only Linux resource snapshot."""
import argparse
import json
import os
import re
import sys
from pathlib import Path, PurePosixPath

GIB = 1 << 30
WORKER = 4 * GIB
RESERVE = 2 * GIB
PROC = PurePosixPath("/proc")


def number(text):
    if not re.fullmatch(r"[0-9]{1,20}", text) or int(text) >= 1 << 64:
        raise ValueError
    return int(text)


def limit(text):
    return text if text == "max" else number(text)


def cpu_max(text):
    quota, period = text.split()
    quota, period = limit(quota), number(period)
    if not quota or not period:
        raise ValueError
    return {"quota_us": quota, "period_us": period}


def counter(text, key, suffix=""):
    values = [line.split()[1:] for line in text.splitlines() if line.split()[:1] == [key]]
    if len(values) != 1 or values[0][1:] != suffix.split() or not values[0]:
        raise ValueError
    return number(values[0][0])


def absolute(text):
    if not text.startswith("/") or "//" in text or "\0" in text:
        raise ValueError
    if any(part in (".", "..") for part in text.split("/")):
        raise ValueError
    return PurePosixPath(text)


def mount_path(text):
    return absolute(re.sub(r"\\(040|011|012|134)", lambda m: chr(int(m[1], 8)), text))


def hierarchy(read):
    # Both proc files describe the calling process's view, including bind mounts.
    membership, = read(PROC / "self/cgroup").splitlines()
    if not membership.startswith("0::"):
        raise ValueError
    group = absolute(membership[3:])
    mounts = []
    for line in read(PROC / "self/mountinfo").splitlines():
        before, _, after = line.partition(" - ")
        if after.split()[:1] == ["cgroup2"]:
            fields = before.split()
            if len(fields) < 6 or len(after.split()) < 3:
                raise ValueError
            mounts.append((mount_path(fields[3]), mount_path(fields[4])))
    # An unrelated bind mount need not hide the process's hierarchy. Require
    # a single covering root and reject mount points that could mask it.
    (root, mount), = (entry for entry in mounts if group.is_relative_to(entry[0]))
    for other_root, other_mount in mounts:
        if other_root == root:
            continue
        if other_mount.is_relative_to(mount) or mount.is_relative_to(other_mount):
            raise ValueError
    return mount / group.relative_to(root), mount, root


def is_global_root(read, mount):
    # A namespace root can look like "/" in both proc files while still having limits.
    for name in ("cgroup.type", "memory.max", "memory.high", "cpu.max"):
        try:
            read(mount / name)
        except FileNotFoundError:
            continue
        return False
    return True


def probe_linux(read, affinity, worker_bytes=WORKER):
    issues = []
    levels = []
    data = {"issues": issues, "cgroups_leaf_first": levels, "suggested_jobs": None}

    def sample(label, operation):
        try:
            return operation()
        except (OSError, ValueError, AttributeError):
            issues.append(f"Missing or invalid {label}")
            return None

    mem = sample("meminfo", lambda: read(PROC / "meminfo")) or ""
    total = sample("MemTotal", lambda: counter(mem, "MemTotal:", "kB") * 1024)
    available = sample("MemAvailable", lambda: counter(mem, "MemAvailable:", "kB") * 1024)
    if total == 0 or (total is not None and available is not None and available > total):
        issues.append("Inconsistent memory readings")
    cpus = sample("CPU affinity", lambda: len(affinity()))
    if cpus == 0:
        issues.append("Empty CPU affinity")
    data.update(memory_total_bytes=total, memory_available_bytes=available, affinity_cpus=cpus)
    data["system_oom_kill"] = sample(
        "system OOM count", lambda: counter(read(PROC / "vmstat"), "oom_kill")
    )

    location = sample("unified cgroup v2 hierarchy", lambda: hierarchy(read))
    if location:
        group, mount, root = location
        while True:
            if group == mount:
                if root == PurePosixPath("/") and sample("root markers", lambda: is_global_root(read, mount)):
                    controllers = sample("root controllers", lambda: read(mount / "cgroup.controllers"))
                    if not {"cpu", "memory"} <= set((controllers or "").split()):
                        issues.append("Unavailable root controllers")
                    break
                issues.append("Ancestors above this mount may be hidden")

            depth = len(levels)

            def field(name, parse):
                return sample(f"{name} at level {depth}", lambda: parse(read(group / name).strip()))

            events = field("memory.events", str)
            levels.append({
                "memory.max": field("memory.max", limit),
                "memory.high": field("memory.high", limit),
                "memory.current": field("memory.current", number),
                "cpu.max": field("cpu.max", cpu_max),
                "oom": sample(f"oom at level {depth}", lambda: counter(events or "", "oom")),
                "oom_kill": sample(f"oom_kill at level {depth}", lambda: counter(events or "", "oom_kill")),
            })
            if group == mount:
                break
            group = group.parent

    if issues:
        data["status"] = "partial"
        return data

    headroom = available
    slots = cpus
    for level in levels:
        for name in ("memory.max", "memory.high"):
            bound = level[name]
            if bound != "max":
                headroom = min(headroom, max(0, bound - level["memory.current"]))
        cpu = level["cpu.max"]
        if cpu["quota_us"] != "max":
            slots = min(slots, cpu["quota_us"] // cpu["period_us"])
    data.update(headroom_bytes=headroom, whole_cpu_slots=slots)
    jobs = min(slots, (headroom - RESERVE) // worker_bytes, 9999)
    if jobs < 1:
        data["status"] = "insufficient"
        minimum = (RESERVE + worker_bytes) // GIB
        issues.append(f"Budget requires one whole CPU and at least {minimum} GiB of headroom")
    else:
        data.update(status="estimate", suggested_jobs=jobs)
    return data


def report(worker_bytes=WORKER):
    if sys.platform == "linux":
        data = probe_linux(lambda p: Path(p).read_text(encoding="utf-8"),
                           lambda: os.sched_getaffinity(0), worker_bytes)
    else:
        data = {"status": "unsupported", "suggested_jobs": None, "issues": ["Requires Linux"]}
    data.update(schema=1, variable="RATTLE_BOOTSTRAP_JOBS", worker_bytes=worker_bytes, reserve_bytes=RESERVE)
    data["limitations"] = (
        "Advisory snapshot only. Uses memory.high as a conservative throttle threshold. "
        "Visible limits and CPU affinity can change. Other workloads, nested workers and "
        "unobserved limits may reduce capacity. OOM counters are cumulative and may overlap. "
        "A suggestion cannot guarantee bootstrap success or prevent OOM."
    )
    return data


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--reference-ceiling", action="store_true",
                        help="print a Stage 1 worker cap if a finite cgroup memory.max is visible")
    parser.add_argument("--worker-gib", action="append",
                        help="budget at least this many GiB per worker (minimum estimate 4 GiB)")
    args = parser.parse_args()
    worker = WORKER
    if args.worker_gib:
        if len(args.worker_gib) != 1 or not re.fullmatch(r"[1-9][0-9]{0,8}", args.worker_gib[0]):
            parser.error("specify --worker-gib once with 1 to 9 decimal digits and no leading zero")
        worker = max(worker, int(args.worker_gib[0]) * GIB)
    data = report(worker)
    if not args.reference_ceiling:
        print(json.dumps(data, indent=2, sort_keys=True))
        return

    # A visible hard limit can lower the driver's estimate even with hidden
    # ancestors. Avoid sizing a long build from transient cache usage.
    limits = [level["memory.max"] for level in data.get("cgroups_leaf_first", ())
              if isinstance(level["memory.max"], int)]
    if limits:
        print(max(1, min(9999, (min(limits) - RESERVE) // worker)))


if __name__ == "__main__":
    main()
