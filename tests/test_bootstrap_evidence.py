"""Exercise the saved bootstrap log and status checks on temporary builds."""

from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from app.bootstrap_evidence import inspect_build


BINARY = b"synthetic fixture"
DIGEST = sha256(BINARY).hexdigest()
STAGES = b"""Stage 0
    Compiling antt
Stage 1
syntax: 2 batches
names: private_module
names: app
MIR: 12 batches
Stage 2
Stage 3
Stage 4
Stage 5
"""
EQUAL = b"Stages 4 and 5 are equal. The compiler is build/rattle, and no theorem covers it.\n"
SUM = DIGEST.encode() + b"  build/rattle\n"


class EvidenceTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.log = self.root / "driver.log"
        self.build = self.root / "build"
        self.log.write_bytes(STAGES + EQUAL + SUM)
        for stage in ("stage4", "stage5"):
            tree = self.build / stage
            tree.mkdir(parents=True)
            (tree / "rattle").write_bytes(BINARY)
            (tree / "core.interface").write_bytes(b"equal")
        (self.build / "rattle").write_bytes(BINARY)

    def test_complete_and_matching(self):
        self.assertEqual(inspect_build(self.log, self.build, 0), {
            "schema": 1, "status": "equal", "driver_exit": 0, "stage": 5,
            "syntax_batches": 2, "named_crates": 2, "mir_batches": 12,
            "matched_files": 2, "compiler_sha256": DIGEST,
        })

    def test_absent_or_failed_exit_cannot_confirm_existing_files(self):
        for code, status in ((None, "incomplete"), (1, "failed"), (137, "failed")):
            result = inspect_build(self.log, self.build, code)
            self.assertEqual(result["status"], status)
            self.assertIsNone(result["compiler_sha256"])
            self.assertIsNone(result["matched_files"])

    def test_running_and_failed_build_needs_no_tree(self):
        self.log.write_bytes(b"Stage 0\nStage 1\nnames: secret\nMIR: 1")
        for code in (None, 2):
            result = inspect_build(self.log, self.root / "absent", code)
            self.assertEqual(result["stage"], 1)
            self.assertEqual(result["named_crates"], 1)
            self.assertIsNone(result["mir_batches"])

    def test_invalid_success_records(self):
        for log in (
            b"", STAGES, STAGES + SUM, STAGES + EQUAL, STAGES + EQUAL + SUM[:-1],
            STAGES + EQUAL + SUM + b"more\n", STAGES + EQUAL * 2 + SUM,
            STAGES.replace(b"Stage 2\n", b"") + EQUAL + SUM,
            STAGES + STAGES + EQUAL + SUM,
            STAGES + EQUAL + SUM.replace(b"build/rattle", b"build/other"),
        ):
            self.log.write_bytes(log)
            with self.subTest(log=log), self.assertRaises(ValueError):
                inspect_build(self.log, self.build, 0)

    def test_log_controls(self):
        for invalid in (-1, 256, False, "0"):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                inspect_build(self.log, self.build, invalid)
        self.log.write_bytes((STAGES + EQUAL + SUM).replace(b"\n", b"\r\n"))
        self.assertEqual(inspect_build(self.log, self.build, 0)["status"], "equal")
        self.log.write_bytes(b"x" * (1 << 20) + b"\n")
        with self.assertRaises(ValueError):
            inspect_build(self.log, self.build)
        with self.assertRaises(ValueError):
            inspect_build(self.root, self.build)

    def test_marker_order_and_wrong_digest(self):
        for log in (EQUAL + SUM, STAGES + b"Stage 6\n", STAGES + EQUAL + b"0" * 64 + b"  build/rattle\n"):
            self.log.write_bytes(log)
            with self.subTest(log=log), self.assertRaises(ValueError):
                inspect_build(self.log, self.build, 0)

    def test_cli_is_read_only_and_omits_private_text(self):
        def invoke(*args):
            return subprocess.run(
                [sys.executable, "-B", "-m", "app.bootstrap_evidence", self.log, self.build, *args],
                cwd=Path(__file__).resolve().parents[1], capture_output=True, timeout=15,
            )

        for args, code, status in (
            ((), 2, "incomplete"), (("--exit-code", "0"), 0, "equal"),
            (("--exit-code", "1"), 1, "failed"),
        ):
            result = invoke(*args)
            self.assertEqual(result.returncode, code)
            self.assertEqual(json.loads(result.stdout)["status"], status)
            self.assertNotIn(b"private_module", result.stdout + result.stderr)
        for args in (
            ("--exit-code", "1", "--exit-code=0"),
            ("--exit-code=0", "--exit-code", "1"),
            ("--exit-code=0", "--exit-code=0"),
            ("--exit=0",),
        ):
            with self.subTest(args=args):
                result = invoke(*args)
                self.assertEqual(result.returncode, 2)
                self.assertNotIn(b"equal", result.stdout)
        (self.build / "stage5/core.interface").write_bytes(b"other")
        result = invoke("--exit-code", "0")
        self.assertEqual(result.returncode, 2)
        self.assertEqual(json.loads(result.stdout)["status"], "invalid")
        self.assertNotIn(b"core.interface", result.stdout + result.stderr)
        self.assertEqual((self.build / "stage5/core.interface").read_bytes(), b"other")
