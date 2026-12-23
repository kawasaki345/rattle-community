"""Process doubles exercise orchestration only. No proof is checked here."""
import contextlib
import io
import json
import subprocess
import unittest
from unittest.mock import patch

from app import recheck_demo as demo


class DemoTests(unittest.TestCase):
    def run_demo(self, exits, reply="result.json"):
        calls = []
        template = demo.DEMO / "project/src/Lib.antt"
        before = template.read_bytes()

        def fake(command, *, cwd, timeout, **kwargs):
            self.assertEqual(command[1:], ["check", "--no-cache", "src"])
            self.assertGreater(timeout, 0)
            source = cwd / "src/Lib.antt"
            calls.append((cwd, source.read_bytes()))
            status = exits[len(calls)-1]
            if status == "timeout":
                raise subprocess.TimeoutExpired(command, timeout)
            return subprocess.CompletedProcess(command, status)

        out = io.StringIO()
        with patch.object(subprocess, "run", fake), contextlib.redirect_stdout(out):
            code = demo.main([str(demo.DEMO / reply), "--antt", __file__])
        self.assertEqual(template.read_bytes(), before)
        self.assertTrue(all(not path.exists() for path, _ in calls))
        return code, json.loads(out.getvalue())["demo_status"], calls

    def test_exact_edit_and_negative_control(self):
        code, status, calls = self.run_demo([0, 1])
        self.assertEqual((code, status), (0, "demo_checked"))
        self.assertNotEqual(calls[0][0], calls[1][0])
        source = (demo.DEMO / "project/src/Lib.antt").read_bytes()
        self.assertEqual([content for _, content in calls],
                         [source.replace(b"{{PROOF}}", x) for x in (b"(flag)", b"(?)")])

    def test_no_verdict_on_unexpected_exit_or_timeout(self):
        for exits in ([0, 0], [0, 2], [0, 3], [3], [-1], ["timeout"], [0, "timeout"]):
            with self.subTest(exits=exits):
                self.assertEqual(self.run_demo(exits)[0], 2)

    def test_refusal_and_bad_response(self):
        self.assertEqual(self.run_demo([1])[:2], (1, "refused"))
        self.assertEqual(self.run_demo([], "proposal.json"), (2, "unverified", []))
