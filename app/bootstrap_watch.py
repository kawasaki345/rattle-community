"""Observe memory in a trusted Linux build session without launching or signaling it."""
import argparse
import json
from pathlib import Path
import sys
import time

from app.bootstrap_proc import sample, session


def observe(pid, count, interval_ms):
    proc = Path("/proc")
    report = {
        "schema": 1, "status": "unavailable", "requested": count,
        "interval_ms": interval_ms, "samples": 0, "skipped": 0,
        "max_processes": None, "max_rss_sum_kib": None, "max_hwm_kib": {},
    }
    began = time.monotonic()
    try:
        start = session(proc, pid)
        for index in range(count):
            if index:
                time.sleep(interval_ms / 1000)
            workers, skipped = sample(proc, pid, start)
            report["skipped"] += skipped
            if not workers:
                continue
            report["samples"] += 1
            report["max_processes"] = max(report["max_processes"] or 0, len(workers))
            rss = sum(current for _, current, _ in workers)
            report["max_rss_sum_kib"] = max(report["max_rss_sum_kib"] or 0, rss)
            peaks = report["max_hwm_kib"]
            for kind, _, hwm in workers:
                peaks[kind] = max(peaks.get(kind, 0), hwm)
    except (OSError, ValueError):
        # Preserve completed observations if the leader exits or changes.
        pass
    report["elapsed_ms"] = round((time.monotonic() - began) * 1000)
    if report["samples"]:
        incomplete = report["samples"] < count or report["skipped"]
        report["status"] = "partial" if incomplete else "sampled"
    return report


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--pid", type=int, action="append", required=True,
                        help="PID of the build session leader")
    parser.add_argument("--samples", type=int, action="append")
    parser.add_argument("--interval-ms", type=int, action="append")
    args = parser.parse_args(argv)
    if any(values and len(values) > 1 for values in vars(args).values()):
        parser.error("each option can be specified only once")
    pid = args.pid[0]
    count = args.samples[0] if args.samples else 30
    interval = args.interval_ms[0] if args.interval_ms else 2000
    if not 1 <= pid <= 2**31 - 1:
        parser.error("expected a positive process ID")
    if not 1 <= count <= 86400:
        parser.error("expected 1 to 86400 samples")
    if not 100 <= interval <= 60000:
        parser.error("interval must be between 100 and 60000 milliseconds")
    report = observe(pid, count, interval)
    print(json.dumps(report, sort_keys=True))
    return 0 if report["status"] == "sampled" else 2


if __name__ == "__main__":
    sys.exit(main())
