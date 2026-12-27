"""Bootstrap memory aggregation and incomplete observations."""
import contextlib
import io
import json
from pathlib import Path
import unittest
from unittest.mock import call, patch

from app import bootstrap_watch as watch


class WatchTests(unittest.TestCase):
    def setUp(self):
        for name, obj, attr in (("leader", watch, "session"), ("sample", watch, "sample"),
                                ("sleep", watch.time, "sleep")):
            mock = patch.object(obj, attr)
            setattr(self, name, mock.start())
            self.addCleanup(mock.stop)
        self.leader.return_value = 777

    def cli(self, count, *options):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = watch.main(["--pid", "42", "--samples", str(count), "--interval-ms", "500", *options])
        self.assertEqual(err.getvalue(), "")
        self.assertNotIn("private", out.getvalue())
        return code, json.loads(out.getvalue())

    def test_separate_concurrent_and_individual_peaks(self):
        self.sample.side_effect = [
            ([("antt", 50, 150), ("antt", 60, 80), ("other", 30, 40)], 0),
            ([("rustc", 120, 220)], 0),
        ]
        code, data = self.cli(2)
        self.assertEqual((code, data["status"], data["samples"]), (0, "sampled", 2))
        self.assertEqual(data["schema"], 1)
        self.assertEqual(set(data), {"schema", "status", "requested", "interval_ms", "samples",
                                     "skipped", "max_processes", "max_rss_sum_kib", "max_hwm_kib", "elapsed_ms"})
        self.assertEqual(data["max_rss_sum_kib"], 140)
        self.assertEqual(data["max_processes"], 3)
        self.assertEqual(data["max_hwm_kib"], {"antt": 150, "rustc": 220, "other": 40})
        self.leader.assert_called_once_with(Path("/proc"), 42)
        self.assertEqual(self.sample.call_args_list, [call(Path("/proc"), 42, 777)] * 2)
        self.sleep.assert_called_once_with(0.5)

    def test_changed_leader(self):
        self.sample.side_effect = [([("bootstrap", 10, 22)], 0), ValueError("private")]
        code, data = self.cli(3)
        self.assertEqual((code, data["status"], data["samples"]), (2, "partial", 1))
        self.assertEqual(data["max_hwm_kib"], {"bootstrap": 22})
        self.assertEqual(self.sample.call_count, 2)

    def test_skipped_workers(self):
        self.sample.return_value = ([("other", 3, 4)], 1)
        code, data = self.cli(2)
        self.assertEqual((code, data["status"], data["skipped"]), (2, "partial", 2))

    def test_missing_is_not_zero(self):
        self.sample.return_value = ([], 1)
        for reason in (None, ProcessLookupError("private"), ValueError("private")):
            self.leader.side_effect = reason
            code, data = self.cli(1)
            self.assertEqual((code, data["status"]), (2, "unavailable"))
            self.assertIsNone(data["max_rss_sum_kib"])
            self.assertIsNone(data["max_processes"])
            self.assertEqual(data["max_hwm_kib"], {})

    def timed(self, monotonic, wall, scans=None):
        # Index by scans started so the two readings must precede each scan.
        self.sample.reset_mock()
        self.sample.return_value = ([("antt", 5, 17)], 0)
        self.sample.side_effect = scans
        with patch.object(watch, "time") as clock:
            clock.monotonic.side_effect = [10, 11.25]
            clock.monotonic_ns.side_effect = lambda: monotonic[self.sample.call_count]
            clock.time_ns.side_effect = lambda: 1_800_000_000_000_000_000 + wall[self.sample.call_count]
            code, data = self.cli(len(monotonic), "--max-gap-ms", "500")
        self.assertEqual((data["schema"], data["gap_budget_ms"], data["elapsed_ms"]), (2, 500, 1250))
        return code, data

    def test_gap_boundary_and_clock_disagreement(self):
        for mono, wall, maxima, over, regressions in (
            (500_000_000, 500_000_000, (500, 500), 0, 0),
            (0, 0, (0, 0), 0, 0),
            (500_000_001, 1, (501, 1), 1, 0),
            (1, 500_000_001, (1, 501), 1, 0),
            (600_000_000, 800_000_001, (600, 801), 1, 0),
            (-1, -1, (None, None), 0, 1),
            (-1, 1, (None, 1), 0, 1),
            (500_000_001, -1, (501, None), 1, 1),
        ):
            with self.subTest(mono=mono, wall=wall):
                code, data = self.timed([10, 10 + mono], [0, wall])
                expected = (2, "partial") if over or regressions else (0, "sampled")
                self.assertEqual((code, data["status"]), expected)
                self.assertEqual((data["max_monotonic_gap_ms"], data["max_wall_gap_ms"]), maxima)
                self.assertEqual((data["gaps_over_budget"], data["clock_regressions"]), (over, regressions))
                self.assertEqual(data["max_hwm_kib"], {"antt": 17})

    def test_only_adjacent_nonempty_scans_count(self):
        hit = ([("rustc", 12, 20)], 0)
        ticks = [0, 300_000_000, 600_000_000, 1_300_000_000, 1_400_000_000]
        code, data = self.timed(ticks, ticks, [hit, ([], 0), hit, hit, ValueError("private")])
        self.assertEqual((code, data["status"], data["samples"]), (2, "partial", 3))
        self.assertEqual((data["max_monotonic_gap_ms"], data["max_wall_gap_ms"]), (700, 700))
        self.assertEqual((data["gaps_over_budget"], data["clock_regressions"]), (2, 0))
        self.assertEqual(data["max_rss_sum_kib"], 12)

    def test_no_gap_without_two_samples(self):
        for workers in ([], [("other", 1, 2)]):
            with self.subTest(workers=workers):
                code, data = self.timed([0], [0], [(workers, 0)])
                expected = (0, "sampled") if workers else (2, "unavailable")
                self.assertEqual((code, data["status"]), expected)
                self.assertIsNone(data["max_monotonic_gap_ms"])
                self.assertIsNone(data["max_wall_gap_ms"])
                self.assertEqual((data["gaps_over_budget"], data["clock_regressions"]), (0, 0))

    def test_bad_ranges(self):
        for args in (["--pid", "0"], ["--pid", "1", "--samples", "-1"],
                     ["--pid", "1", "--pid", "42"], ["--pid", "1", "--p=42"],
                     ["--pid", "1", "--samples", "1", "--samples=2"],
                     ["--pid", "1", "--interval-ms=100", "--interval-ms=100"],
                     ["--pid", "2", "--interval-ms", "0"],
                     ["--pid", "2", "--max-gap-ms", "1999"],
                     ["--pid", "2", "--interval-ms", "500", "--max-gap-ms=499"],
                     ["--pid", "2", "--max-gap-ms", "2000.1"],
                     ["--pid", "2", "--max-gap-ms", "2000", "--max-gap-ms=2000"],
                     ["--pid", "3", "--samples", "999999999"]):
            with self.subTest(args=args), contextlib.redirect_stderr(io.StringIO()):
                with self.assertRaises(SystemExit) as error:
                    watch.main(args)
                self.assertEqual(error.exception.code, 2)
        self.leader.assert_not_called()
