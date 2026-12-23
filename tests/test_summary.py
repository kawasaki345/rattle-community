# SPDX-License-Identifier: Apache-2.0

"""CLI regression tests for antt/bench/cross/summarize.py."""

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "antt/bench/cross/summarize.py"
HEADER = "system\tcase\trep\twall_s\tuser_s\tsys_s\tmaxrss_kb\texit\tload1\tdetail\n"


def run(system, case, wall, status=0, *, rss=1024, detail="", rep=1):
    return f"{system}\t{case}\t{rep}\t{wall}\t0\t0\t{rss}\t{status}\t0\t{detail}\n"


def summarize(*files):
    with tempfile.TemporaryDirectory() as tmp:
        paths = []
        for i, rows in enumerate(files):
            path = Path(tmp) / f"{i}.tsv"
            path.write_text(HEADER + "".join(rows), encoding="utf-8")
            paths.append(path)
        output = subprocess.check_output(
            [sys.executable, "-B", "-X", "utf8", SCRIPT, *paths], encoding="utf-8"
        )
    wall, rss = output.split("### Peak resident memory")
    return wall.splitlines(), rss.splitlines()


class SummaryTests(unittest.TestCase):
    def test_failed_base(self):
        # Upstream #1716: 2.000 is a process time, not an adjusted cost.
        wall, rss = summarize([
            run("antt", "base", 0.50, 1, rss=1000, detail="failed"),
            run("antt", "big", 2.00, rss=2000),
        ])
        self.assertIn("| base | failed (exit 1) |", wall)
        self.assertIn("| big | no baseline (base failed) [2.00–2.00] n=1 |", wall)
        self.assertIn("| base | — |", rss)
        self.assertIn("| big | 2 |", rss)

    def test_absent_base_with_partial_case_failure(self):
        wall, rss = summarize([
            run("antt", "big", 2, rss=2048),
            run("antt", "big", 4, rss=4096, rep=2),
            run("antt", "big", 600, 124, rep=3),
        ])
        self.assertIn("| big | no baseline (base missing) [2.00–4.00] n=2 (1× timeout) |", wall)
        self.assertIn("| big | 3 |", rss)

    def test_successful_medians_and_zero_control(self):
        wall, rss = summarize([
            run("antt", "base", 1),
            run("antt", "base", 3, rep=2),
            run("antt", "base", 600, 124, rep=3),
            run("antt", "big", 5),
            run("antt", "big", 9, rep=2),
            run("lean", "base", 0),
            run("lean", "big", 2),
        ])
        self.assertIn("| base | 2.000 [1.00–3.00] n=2 (1× timeout) | 0.000 [0.00–0.00] n=1 |", wall)
        self.assertIn("| big | 5.000 [5.00–9.00] n=2 | 2.000 [2.00–2.00] n=1 |", wall)
        self.assertIn("| base | 1 | 1 |", rss)

    def test_controls_match_system_and_family_across_files(self):
        wall, _ = summarize(
            [run("antt", "base", 1), run("antt", "antt_base", 3),
             run("antt", "cctt_base", 1, 137)],
            [run("antt", "big", 5), run("antt", "antt_nf_1000", 5),
             run("antt", "cctt_elab_1000", 5), run("antt-new", "antt_conv_1000", 5)],
        )
        self.assertIn("| big | 4.000 [5.00–5.00] n=1 | — |", wall)
        self.assertIn("| antt_base | 3.000 [3.00–3.00] n=1 | — |", wall)
        self.assertIn("| antt_nf_1000 | 2.000 [5.00–5.00] n=1 | — |", wall)
        self.assertIn("| cctt_elab_1000 | no baseline (cctt_base failed) [5.00–5.00] n=1 | — |", wall)
        self.assertIn("| antt_conv_1000 | — | no baseline (antt_base missing) [5.00–5.00] n=1 |", wall)

    def test_all_case_failures_take_priority_over_missing_control(self):
        wall, rss = summarize([
            run("antt", "big", 600, 124),
            run("antt", "big", 1, 137, rep=2),
            run("antt", "big", 1, 1, detail="Stack overflow", rep=3),
            run("antt", "big", 1, 1, detail="ResourceLimit", rep=4),
            run("antt", "big", 1, 2, rep=5),
        ])
        self.assertIn("| big | failed (exit 2)/out of memory/refused (ResourceLimit)/stack overflow/timeout |", wall)
        self.assertIn("| big | — |", rss)

    def test_real_cases_are_raw_even_with_same_system_base(self):
        wall, rss = summarize(
            [run("antt", "base", 1)],
            [run("antt", "real-lib", 3), run("antt", "real-lib", 600, 124, rep=2),
             run("antt-real", "real-collections-Finset", 5)],
        )
        self.assertIn("| real-lib | raw 3.000 [3.00–3.00] n=1 (1× timeout) | — |", wall)
        self.assertIn("| real-collections-Finset | — | raw 5.000 [5.00–5.00] n=1 |", wall)
        self.assertIn("| real-lib | 1 | — |", rss)


if __name__ == "__main__":
    unittest.main()
