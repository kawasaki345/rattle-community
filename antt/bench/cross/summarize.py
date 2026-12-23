#!/usr/bin/env python3
# Copyright 2026 Anthropic PBC
# SPDX-License-Identifier: Apache-2.0
# Modified by Rattle Community to flag unavailable baselines and label real.sh timings.

"""Summarize run.sh's TSV into the tables the note quotes (bench/cross/README.md).

Usage: summarize.py OUT.tsv [OUT2.tsv …]   (several files are concatenated; same columns)

Per (system, case): the median, min and max of wall time over the repetitions that succeeded,
the median peak RSS, and how many runs failed or timed out. The per-definition cost is reported
as median(case) − median(base) for the same system — base is the prelude alone, so process
start-up, library loading and prelude checking cancel. run.sh names that case "base";
run_negpath.sh names it "<system>_base" and its cases "<system>_<form>_<n>", and each case is
matched to the base of its own kind, so the two runners' files may be summarized together.
A missing or entirely failed base leaves the difference unavailable. Base rows and real.sh's
real-* cases report whole-process medians, even when the runners share a system label. A row
where every repetition failed says why instead of giving a number; a row where some failed gives
the median of the rest and counts the failures. Output: a markdown table per quantity on stdout.
"""

import csv
import re
import statistics
import sys
from collections import defaultdict

ORDER = ["antt", "smalltt", "agda", "lean", "cctt"]


def load(paths):
    rows = []
    for p in paths:
        # detail fields are free text cut at a byte count: tolerate a split multibyte character,
        # and never let a quote character in them start a quoted field
        with open(p, encoding="utf-8", errors="replace") as f:
            for r in csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE):
                rows.append(r)
    return rows


def main():
    rows = load(sys.argv[1:])
    by = defaultdict(list)
    for r in rows:
        by[(r["system"], r["case"])].append(r)
    systems = [s for s in ORDER if any(k[0] == s for k in by)] + sorted(
        {k[0] for k in by} - set(ORDER)
    )
    cases = []
    for r in rows:
        if r["case"] not in cases:
            cases.append(r["case"])

    def stats(sysname, case):
        rs = by.get((sysname, case), [])
        ok = [r for r in rs if r["exit"] == "0"]
        bad = [r for r in rs if r["exit"] != "0"]
        if not rs:
            return None
        walls = [float(r["wall_s"]) for r in ok]
        rss = [int(r["maxrss_kb"]) for r in ok]
        return {
            "n": len(ok),
            "bad": bad,
            "med": statistics.median(walls) if walls else None,
            "lo": min(walls) if walls else None,
            "hi": max(walls) if walls else None,
            "rss": statistics.median(rss) if rss else None,
        }

    def fail_text(st):
        kinds = set()
        for r in st["bad"]:
            d = r["detail"]
            if r["exit"] == "124":
                kinds.add("timeout")
            elif re.search(
                r"overflowed its stack|[Ss]tack overflow|Stack space overflow", d
            ):
                kinds.add("stack overflow")  # Rust's, Lean's and GHC's spellings
            elif "ResourceLimit" in d:
                kinds.add(
                    "refused (ResourceLimit)"
                )  # antt's per-definition value budget
            elif "rsscap: killed" in d or r["exit"] == "137":
                kinds.add(
                    "out of memory"
                )  # the memory cap, or the machine's OOM killer (SIGKILL)
            else:
                kinds.add("failed (exit %s)" % r["exit"])
        return "/".join(sorted(kinds))

    print(
        "### Wall time in seconds\n\n"
        "Per definition, median(case) − median(base). Base rows and raw real-* rows "
        "show whole-process medians. [min–max of case] covers n successful runs.\n"
    )
    print("| case | " + " | ".join(systems) + " |")
    print("|---|" + "---|" * len(systems))

    # run.sh's cases subtract the case "base"; run_negpath.sh's ("<family>_<form>_<n>") subtract
    # "<family>_base", family being the case's own prefix (antt_nf_1000 → antt_base)
    negpath_case = re.compile(r"^([a-z]+)_(base|nf|conv|elab)(_|$)")

    def wall_time(s, c, median):
        if c.startswith("real-"):
            return f"raw {median:.3f}"
        if c == "base" or c.endswith("_base"):
            return f"{median:.3f}"

        m = negpath_case.match(c)
        base = m.group(1) + "_base" if m else "base"
        control = stats(s, base)
        if control is None:
            return f"no baseline ({base} missing)"
        if control["med"] is None:
            return f"no baseline ({base} failed)"
        return f"{median - control['med']:.3f}"

    for c in cases:
        cells = []
        for s in systems:
            st = stats(s, c)
            if st is None:
                cells.append("—")
            elif st["bad"] and not st["n"]:
                cells.append(fail_text(st))
            else:
                cell = wall_time(s, c, st["med"])
                cell += f" [{st['lo']:.2f}–{st['hi']:.2f}] n={st['n']}"
                if st["bad"]:
                    cell += f" ({len(st['bad'])}× {fail_text(st)})"
                cells.append(cell)
        print(f"| {c} | " + " | ".join(cells) + " |")
    print(
        "\n### Peak resident memory of the whole process, MB (median over successful runs)\n"
    )
    print("| case | " + " | ".join(systems) + " |")
    print("|---|" + "---|" * len(systems))
    for c in cases:
        cells = []
        for s in systems:
            st = stats(s, c)
            cells.append(
                "—" if st is None or st["rss"] is None else f"{st['rss'] / 1024:.0f}"
            )
        print(f"| {c} | " + " | ".join(cells) + " |")


if __name__ == "__main__":
    main()
