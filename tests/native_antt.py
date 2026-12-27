"""Explicit Linux tests for freshly built, trusted AnTT binaries and public inputs."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from integration.adapters.diagnostics import normalize
from integration.adapters.exchange import review, validate


ROOT = Path(__file__).resolve().parents[1]
DEMO = ROOT / "integration/examples"
BIN = Path(os.environ.get("ANTT_BIN_DIR", ROOT / "antt/target/debug")).resolve()


class NativeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        for name in ("antt", "antt-core"):
            binary = BIN / name
            if not (binary.is_file() and os.access(binary, os.X_OK)):
                raise RuntimeError(f"Build {name} first or set ANTT_BIN_DIR")
        response = review(DEMO / "task.json", DEMO / "result.json")
        cls.solution = response["candidate_proof"]
        cls.template = (DEMO / "project/src/Lib.antt").read_bytes()

    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.project = Path(temporary.name)
        (self.project / "src").mkdir()
        self.source = self.project / "src/Lib.antt"
        (self.project / "antt-project.json").write_bytes(
            (DEMO / "project/antt-project.json").read_bytes()
        )
        self.cache = self.project / "fresh-cache"

    def invoke(self, *args, expected=0):
        result = subprocess.run(
            args, cwd=self.project, timeout=90, capture_output=True,
            env={**os.environ, "ANTT_CACHE_DIR": str(self.cache)},
        )
        self.assertEqual(result.returncode, expected,
                         f"{Path(args[0]).name} {args[1]} returned {result.returncode}")
        return result.stdout

    def report(self, term, code):
        source = self.template.replace(b"{{PROOF}}", f"({term})".encode())
        self.source.write_bytes(source)
        self.invoke(BIN / "antt", "check", "--no-cache", "src", expected=code)
        raw = self.invoke(BIN / "antt", "report", "--no-cache", "src/Lib.antt", expected=code)
        doc = json.loads(raw)
        self.assertEqual(self.source.read_bytes(), source)
        self.assertEqual(doc["caught"], [])
        self.assertIsNone(doc["stopped"])
        self.assertTrue(doc["elaborated_this_run"])
        self.assertEqual(doc["reused_declarations"], 0)
        self.assertEqual(doc["verdict"], "accepted" if code == 0 else "rejected:user")
        self.assertEqual(len(doc["declarations"]), 1)
        decl = doc["declarations"][0]
        self.assertEqual(decl["name"], "chooseFlag")
        self.assertIs(decl["kernel_checked"], code == 0)
        diagnostics = normalize(doc)
        for entry in diagnostics:
            validate("diagnostic", entry)
        return doc, diagnostics

    def test_term_and_both_kernels(self):
        doc, diagnostics = self.report(self.solution, 0)
        self.assertEqual(diagnostics, [])
        self.assertIs(doc["trust"]["clean"], True)
        self.assertEqual(doc["holes"], {"declarations": 0, "goals": 0})
        self.assertEqual(doc["declarations"][0]["status"], "admitted")
        # A no-cache check emits no object for antt-core. Populate a new private
        # cache with a separate project check before inspecting the actual term.
        self.assertFalse(self.cache.exists() and any(self.cache.iterdir()))
        self.invoke(BIN / "antt", "check", "src")
        self.assertTrue(any(self.cache.rglob("*.oantt")))
        shown = self.invoke(BIN / "antt-core", "--kernel", "both", "--show",
                            "flagdemo.chooseFlag", self.cache)
        self.assertIn(b"flagdemo.chooseFlag", shown)

    def test_rejected_hole(self):
        doc, diagnostics = self.report("?", 1)
        self.assertEqual(doc["declarations"][0]["status"], "has-holes")
        self.assertEqual(diagnostics, [
            {"version": "v1", "category": "hole", "line": 2, "column": 29}
        ])

    def test_wrong_universe(self):
        doc, diagnostics = self.report("Type 0", 1)
        self.assertEqual(doc["declarations"][0]["errors"][0]["kind"], "TypeMismatch")
        self.assertEqual([d["category"] for d in diagnostics], ["type"])

    def test_unbound_name(self):
        _, diagnostics = self.report("missingName", 1)
        self.assertEqual([d["category"] for d in diagnostics], ["scope"])

    def check_demo_reply(self, reply, code, status, core=None):
        before = reply.read_bytes()
        command = [sys.executable, "-B", "-m", "app.recheck_demo",
                   str(reply), "--antt", str(BIN / "antt")]
        if core is not None:
            command.extend(["--antt-core", str(core)])
        # Even a successful core check must leave the inherited cache alone.
        self.cache.mkdir(exist_ok=True)
        sentinel = self.cache / "old.oantt"
        sentinel.write_bytes(b"unrelated")
        trial = subprocess.run(
            command, cwd=ROOT, capture_output=True, timeout=150,
            env={**os.environ, "ANTT_CACHE_DIR": str(self.cache)},
        )
        self.assertEqual(list(self.cache.iterdir()), [sentinel])
        self.assertEqual(sentinel.read_bytes(), b"unrelated")
        self.assertEqual(reply.read_bytes(), before)
        self.assertEqual((DEMO / "project/src/Lib.antt").read_bytes(), self.template)
        self.assertEqual(trial.returncode, code)
        self.assertEqual(len(trial.stderr), 0, "unexpected CLI diagnostics")
        expected = json.dumps({"demo_status": status}).encode() + b"\n"
        self.assertTrue(trial.stdout == expected, f"expected only the {status} status")

    def check_demo_terms(self, success, core=None):
        example = DEMO / "result.json"
        self.assertEqual(self.solution, "flag")
        with self.subTest(term="flag"):
            self.check_demo_reply(example, 0, success, core)
        response = json.loads(example.read_bytes())
        reply = self.project / "reply.json"
        for term, code, status in (("fallback", 0, success),
                                   ("missingName", 1, "refused"),
                                   ("Type 0", 1, "refused")):
            with self.subTest(term=term):
                reply.write_text(json.dumps({**response, "candidate_proof": term}), encoding="utf-8")
                self.check_demo_reply(reply, code, status, core)

    def test_local_recheck_cli(self):
        self.check_demo_terms("demo_checked")

    def test_local_recheck_cli_both_kernels(self):
        self.check_demo_terms("demo_checked_both", BIN / "antt-core")

    def test_local_recheck_cli_missing_core(self):
        self.check_demo_reply(DEMO / "result.json", 2, "unverified", self.project / "missing-core")
