"""Count visible small-crate retry announcements without inferring success."""

import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from app.bootstrap_evidence import inspect_build


STAGE = b"Stage 1\n"
SYNTAX = b"syntax: 2 batches\n"
NAME = b"names: private_2\n"
RETRY = b"names retry: Crate_private_2 reached the process memory limit, retrying with import rounds\n"
PLAN = b"MIR: 12 batches\n"


class SmallEventTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.log = Path(tmp.name) / "driver.log"
        self.build = Path(tmp.name) / "absent"

    def invoke(self, *args):
        result = subprocess.run(
            [sys.executable, "-B", "-m", "app.bootstrap_evidence", self.log, self.build,
             "--small-events", *args],
            cwd=Path(__file__).resolve().parents[1], capture_output=True, timeout=15,
        )
        for private in (b"private_2", b"driver.log", b"names retry:"):
            self.assertNotIn(private, result.stdout + result.stderr)
        return result

    def test_only_exact_messages_for_the_current_announcement_count(self):
        active = STAGE + SYNTAX + NAME
        for data, count in (
            (SYNTAX + NAME + RETRY + STAGE + NAME + RETRY, 0),
            (STAGE + b"syntax: 0 batches\n" + NAME + RETRY, 0),
            (STAGE + SYNTAX + RETRY + NAME + b"names: other\n" + RETRY, 0),
            (active + b"names:bad\n" + RETRY, 0),
            (active + SYNTAX + RETRY, 0),
            (active + b"MIR: broken\n" + RETRY, 0),
            (active + b"names: 1bad\n" + RETRY.replace(b"private_2", b"1bad"), 0),
            (active + b"MIR: 0 batches\n" + NAME + RETRY, 0),
            (active + RETRY.replace(b"private_2", b"other") + RETRY, 1),
            (active + b"note: " + RETRY + RETRY[:-1] + b" extra\n" + RETRY[:-1], 0),
            (active + RETRY.replace(b"Crate_", b"Imported_") + RETRY.replace(b"rounds", b"parts"), 0),
            (active + PLAN + RETRY + b"Stage 2\n" + SYNTAX + NAME + RETRY, 0),
            (active + RETRY + b"other output\n" + RETRY + NAME + RETRY, 2),
        ):
            with self.subTest(data=data):
                self.log.write_bytes(b"Stage 0\n" + data)
                report = inspect_build(self.log, self.build, small_events=True)
                self.assertEqual(report["status"], "incomplete")
                self.assertEqual(report["memory_events"]["small_crates"], count)

    def test_failed_driver_preserves_other_events_and_legacy_schemas(self):
        split = b"splitting %s_private_2 after reaching the process memory limit\n"
        mir = b"MIR: Together0 reached the process memory limit, retrying individual batches\n"
        piece = b"assembly: PieceGroup0 reached the process memory limit, retrying individual pieces\n"
        log = (b"Stage 0\n" + STAGE + SYNTAX + NAME + RETRY * 2 + split % b"Imported"
               + split % b"Crate" + PLAN + mir + b"code: 1 pieces\n" + piece)
        self.log.write_bytes(log.replace(b"\n", b"\r\n"))
        base = inspect_build(self.log, self.build, 3)
        self.assertEqual(base["schema"], 1)
        self.assertEqual(base["status"], "failed")
        self.assertNotIn("memory_events", base)
        counts = {"imports": 1, "finishes": 1, "mir_groups": 1, "piece_groups": 1}
        self.assertEqual(inspect_build(self.log, self.build, 3, piece_events=True),
                         {**base, "schema": 4, "memory_events": counts})
        expected = {**base, "schema": 6, "memory_events": {**counts, "small_crates": 1}}
        self.assertEqual(inspect_build(self.log, self.build, 3, small_events=True), expected)
        result = self.invoke("--exit-code=3", "--piece-events", "--memory-events")
        self.assertEqual(result.returncode, 1)
        self.assertEqual(json.loads(result.stdout), expected)

    def test_signal_retains_retries_across_matching_restarts(self):
        first = b"Stage 0\n" + STAGE + SYNTAX + NAME + RETRY + PLAN
        second = STAGE + SYNTAX + RETRY + NAME + RETRY + PLAN
        self.log.write_bytes(first + second)
        args = ("--driver-signal=15", "--stage1-restarts=1")
        legacy = inspect_build(self.log, self.build, driver_signal=15, stage1_restarts=1)
        self.assertEqual(legacy["schema"], 5)
        self.assertNotIn("memory_events", legacy)
        result = self.invoke(*args)
        self.assertEqual(result.returncode, 1)
        self.assertEqual(json.loads(result.stdout), {
            **legacy, "schema": 6, "status": "failed", "driver_signal": 15,
            "memory_events": {"imports": 0, "finishes": 0, "mir_groups": 0,
                              "piece_groups": 0, "small_crates": 2},
        })
        self.log.write_bytes(first + second.replace(NAME, b"names: changed\n"))
        invalid = self.invoke(*args)
        self.assertEqual(invalid.returncode, 2)
        self.assertEqual(json.loads(invalid.stdout), {"schema": 6, "status": "invalid"})

    def test_option_requires_a_boolean_and_may_appear_once(self):
        self.log.write_bytes(b"Stage 0\n" + STAGE + SYNTAX + NAME + RETRY)
        for value in (1, 0, "yes", None):
            with self.subTest(value=value), self.assertRaises(ValueError):
                inspect_build(self.log, self.build, small_events=value)
        duplicate = self.invoke("--small-events")
        self.assertEqual(duplicate.returncode, 2)
        self.assertFalse(duplicate.stdout)
        pending = self.invoke()
        self.assertEqual(pending.returncode, 2)
        report = json.loads(pending.stdout)
        self.assertEqual((report["schema"], report["status"]), (6, "incomplete"))
        self.assertEqual(report["memory_events"]["small_crates"], 1)
