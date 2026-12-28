"""Observe memory in a trusted Linux build session without launching or signaling it."""
import argparse
import json
from pathlib import Path
import sys
import time

from app.bootstrap_proc import sample, session


def _record_gap(report, previous, current):
    over = backwards = False
    for key, start, end in zip(("max_monotonic_gap_ms", "max_wall_gap_ms"), previous, current):
        delta = end - start
        if delta < 0:
            backwards = True
            continue
        # Round up so a displayed maximum cannot hide a sub-ms overrun.
        report[key] = max(report[key] or 0, (delta + 999_999) // 1_000_000)
        if delta > report["gap_budget_ms"] * 1_000_000:
            over = True
    report["gaps_over_budget"] += int(over)
    report["clock_regressions"] += int(backwards)


def observe(pid, count, interval_ms, *, max_gap_ms=None, include_swap=False):
    proc = Path("/proc")
    report = {
        "schema": 1, "status": "unavailable", "requested": count,
        "interval_ms": interval_ms, "samples": 0, "skipped": 0,
        "max_processes": None, "max_rss_sum_kib": None, "max_hwm_kib": {},
    }
    previous = None
    if max_gap_ms is not None:
        report.update(schema=2, gap_budget_ms=max_gap_ms, max_monotonic_gap_ms=None,
                      max_wall_gap_ms=None, gaps_over_budget=0, clock_regressions=0)
    if include_swap:
        report.update(schema=3, max_swap_sum_kib=None, max_rss_plus_swap_sum_kib=None)
    began = time.monotonic()
    try:
        start = session(proc, pid)
        for index in range(count):
            if index:
                time.sleep(interval_ms / 1000)
            if max_gap_ms is not None:
                started = time.monotonic_ns(), time.time_ns()
            if include_swap:
                workers, skipped = sample(proc, pid, start, include_swap=True)
            else:
                workers, skipped = sample(proc, pid, start)
            report["skipped"] += skipped
            if not workers:
                continue
            if max_gap_ms is not None:
                if previous is not None:
                    _record_gap(report, previous, started)
                previous = started
            report["samples"] += 1
            report["max_processes"] = max(report["max_processes"] or 0, len(workers))
            rss = sum(row[1] for row in workers)
            if include_swap:
                swap = sum(row[3] for row in workers)
                report["max_swap_sum_kib"] = max(report["max_swap_sum_kib"] or 0, swap)
                # Take the peak of scan totals. RSS and swap can peak at different times.
                combined = report["max_rss_plus_swap_sum_kib"]
                report["max_rss_plus_swap_sum_kib"] = max(combined or 0, rss + swap)
            report["max_rss_sum_kib"] = max(report["max_rss_sum_kib"] or 0, rss)
            peaks = report["max_hwm_kib"]
            for kind, _, hwm, *_ in workers:
                peaks[kind] = max(peaks.get(kind, 0), hwm)
    except (OSError, ValueError):
        # Preserve completed observations if the leader exits or changes.
        pass
    report["elapsed_ms"] = round((time.monotonic() - began) * 1000)
    if report["samples"]:
        incomplete = report["samples"] < count or report["skipped"]
        if max_gap_ms is not None:
            incomplete = incomplete or report["gaps_over_budget"] or report["clock_regressions"]
        report["status"] = "partial" if incomplete else "sampled"
    return report


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--pid", type=int, action="append", required=True,
                        help="PID of the build session leader")
    parser.add_argument("--samples", type=int, action="append")
    parser.add_argument("--interval-ms", type=int, action="append")
    parser.add_argument("--max-gap-ms", type=int, action="append",
                        help="mark partial if consecutive nonempty scan starts are farther apart")
    parser.add_argument("--swap", action="append_const", const=True,
                        help="include private anonymous swap and combined RSS plus swap totals")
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
    budget = args.max_gap_ms[0] if args.max_gap_ms else None
    if budget is not None and budget < interval:
        parser.error("maximum gap must be at least the interval")
    report = observe(pid, count, interval, max_gap_ms=budget, include_swap=bool(args.swap))
    print(json.dumps(report, sort_keys=True))
    return 0 if report["status"] == "sampled" else 2


if __name__ == "__main__":
    sys.exit(main())
