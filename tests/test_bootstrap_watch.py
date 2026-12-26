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

    def cli(self, count):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = watch.main(["--pid", "42", "--samples", str(count), "--interval-ms", "500"])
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

    def test_bad_ranges(self):
        for args in (["--pid", "0"], ["--pid", "1", "--samples", "-1"],
                     ["--pid", "1", "--pid", "42"], ["--pid", "1", "--p=42"],
                     ["--pid", "1", "--samples", "1", "--samples=2"],
                     ["--pid", "1", "--interval-ms=100", "--interval-ms=100"],
                     ["--pid", "2", "--interval-ms", "0"],
                     ["--pid", "3", "--samples", "999999999"]):
            with self.subTest(args=args), contextlib.redirect_stderr(io.StringIO()):
                with self.assertRaises(SystemExit) as error:
                    watch.main(args)
                self.assertEqual(error.exception.code, 2)
        self.leader.assert_not_called()
