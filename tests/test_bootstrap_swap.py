"""Exercise opt-in swap sampling through a synthetic proc tree, never the host."""
import contextlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from app import bootstrap_watch as watch
from app.bootstrap_proc import sample


class SwapTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.proc = Path(tmp.name)
        for pid, name in ((41, "private-name"), (42, "antt")):
            entry = self.proc / str(pid)
            entry.mkdir()
            fields = [pid, f"({name})", "S", 1, pid, 41, *([0] * 15), 700]
            (entry / "stat").write_bytes(" ".join(map(str, fields)).encode())
            (entry / "cmdline").write_bytes(b"/private-input\x00")
        self.memory(41, 0, 0, 0)

    def memory(self, pid, rss, hwm, swap):
        field = f"VmSwap:\t {swap} kB\n" if isinstance(swap, int) else swap
        text = f"VmRSS: {rss} kB\n{field}VmHWM: {hwm} kB\n"
        (self.proc / str(pid) / "status").write_bytes(text.encode())

    def cli(self, *options, count=1, advance=None):
        out, err = io.StringIO(), io.StringIO()
        with (patch.object(watch, "Path", return_value=self.proc),
              patch.object(watch, "time") as clock,
              contextlib.redirect_stdout(out), contextlib.redirect_stderr(err)):
            clock.monotonic.side_effect = [1, 2]
            clock.monotonic_ns.side_effect = [0, 500_000_001]
            clock.time_ns.side_effect = [0, 500_000_000]
            clock.sleep.side_effect = advance
            code = watch.main(["--pid", "41", "--samples", str(count), "--interval-ms", "500", *options])
        self.assertEqual(err.getvalue(), "")
        self.assertNotIn("private", out.getvalue())
        return code, json.loads(out.getvalue())

    def test_one_status_read_per_member(self):
        self.memory(42, 10, 20, 31)
        read = Path.read_bytes
        seen = []

        def trace(path):
            self.assertIn(path.name, {"stat", "status"})
            if path.name == "status":
                seen.append(path.parent.name)
            return read(path)

        with patch.object(Path, "read_bytes", trace):
            rows, skipped = sample(self.proc, 41, 700, include_swap=True)
        self.assertCountEqual(seen, ["41", "42"])
        self.assertEqual(skipped, 0)
        self.assertCountEqual(rows, [("other", 0, 0, 0), ("antt", 10, 20, 31)])

    def test_invalid_swap_is_required_only_on_request(self):
        for field in ("", "VmSwap: 4 kB\nVmSwap: 4 kB\n", "VmSwap: -1 kB\n", "VmSwap: 1 KB\n",
                      "VmSwap: 18446744073709551616 kB\n", "VmSwap: 3\n", "VmSwap: 5 kB extra\n"):
            with self.subTest(field=field):
                self.memory(42, 10, 20, field)
                rows, skipped = sample(self.proc, 41, 700)
                self.assertCountEqual(rows, [("other", 0, 0), ("antt", 10, 20)])
                self.assertEqual(skipped, 0)
                self.assertEqual(sample(self.proc, 41, 700, include_swap=True), ([("other", 0, 0, 0)], 1))

    def test_peak_of_sums_not_sum_of_peaks(self):
        # RSS, swap and their sum each peak at a different scan.
        scans = iter(((100, 1, 0, 0), (5, 40, 5, 50), (40, 60, 40, 5)))

        def advance(_):
            left, left_swap, right, right_swap = next(scans)
            self.memory(41, left, 120, left_swap)
            self.memory(42, right, 80, right_swap)

        advance(0)
        code, data = self.cli("--swap", count=3, advance=advance)
        self.assertEqual(code, 0)
        self.assertEqual(data, {
            "schema": 3, "status": "sampled", "requested": 3, "samples": 3, "skipped": 0,
            "interval_ms": 500, "elapsed_ms": 1000, "max_processes": 2,
            "max_hwm_kib": {"other": 120, "antt": 80}, "max_rss_sum_kib": 100,
            "max_swap_sum_kib": 90, "max_rss_plus_swap_sum_kib": 145,
        })

    def test_skipped_member_and_no_usable_members(self):
        self.memory(42, 10, 20, "")
        for options, schema in (((), 1), (("--max-gap-ms", "500"), 2)):
            code, data = self.cli(*options)
            self.assertEqual((code, data["schema"], data["max_rss_sum_kib"]), (0, schema, 10))
            self.assertFalse(any("swap" in key for key in data))
        for missing, status, peak in ((1, "partial", 0), (2, "unavailable", None)):
            if missing == 2:
                self.memory(41, 10, 20, "")
            code, data = self.cli("--swap")
            self.assertEqual((code, data["status"], data["skipped"]), (2, status, missing))
            for key in ("max_rss_sum_kib", "max_swap_sum_kib", "max_rss_plus_swap_sum_kib"):
                self.assertEqual(data[key], peak)

    def test_gap_budget_with_swap(self):
        self.memory(42, 10, 20, 1)
        code, data = self.cli("--swap", "--max-gap-ms", "500", count=2)
        self.assertEqual((code, data["schema"], data["status"]), (2, 3, "partial"))
        self.assertEqual((data["gap_budget_ms"], data["max_monotonic_gap_ms"], data["max_wall_gap_ms"]),
                         (500, 501, 500))
        self.assertEqual((data["gaps_over_budget"], data["clock_regressions"]), (1, 0))
        self.assertEqual((data["max_swap_sum_kib"], data["max_rss_plus_swap_sum_kib"]), (1, 11))

    def test_bad_swap_options(self):
        for options in (["--swap", "--swap"], ["--swap=true"], ["--swa"]):
            with self.subTest(options=options), patch.object(watch, "observe") as observe:
                with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as error:
                    watch.main(["--pid", "41", *options])
                self.assertEqual(error.exception.code, 2)
                observe.assert_not_called()


if __name__ == "__main__":
    unittest.main()
