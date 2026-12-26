"""Process doubles exercise orchestration only. No proof is checked here."""
import contextlib
import io
import json
import subprocess
import unittest
from unittest.mock import patch

from app import recheck_demo as demo


def report(status):
    """The relevant fields of the bundled demo's no-cache AnTT reports."""
    admitted = status == "admitted"
    hole = status == "has-holes"
    span = {"file": "src/Lib.antt", "start": [2, 29], "end": [2, 30], "bytes": [84, 85]}
    decl = {
        "name": "chooseFlag", "kind": "definition", "status": status,
        "signature": "admitted" if admitted or hole else "rejected",
        "assumed": False, "reused": False, "clauses_unconfirmed": hole,
        "depends_on_holes": [], "depends_on_unadmitted": [], "obligations": [],
        "goals": [{"span": span, "probe": None}] if hole else [],
        "errors": [{"kind": "Scope", "span": span}] if status == "rejected" else [],
        "kernel_checked": admitted, "kernel": {"name": "flagdemo.chooseFlag"} if admitted else None,
    }
    return {
        "file": "src/Lib.antt", "modules": [], "caught": [], "stopped": None,
        "module": "flagdemo", "origin": "elaborated this run",
        "elaborated_this_run": True, "reused_declarations": 0, "declarations": [decl],
        "verdict": "accepted" if admitted else "rejected:user",
        "trust": {"clean": True, "assumed": [], "native_extensions": [],
                  "on_trust": [], "on_trust_elsewhere": 0},
        "holes": {"declarations": int(hole), "goals": int(hole)},
    }


class DemoTests(unittest.TestCase):
    def run_demo(self, exits=(0, 1), reply="result.json", *, candidate=None, control=None,
                 report_exits=None):
        calls = []
        self.report_roots = []
        template = demo.DEMO / "project/src/Lib.antt"
        before = template.read_bytes()

        def fake(command, *, cwd, timeout, stdout, **kwargs):
            self.assertGreater(timeout, 0)
            source = (cwd / "src/Lib.antt").read_bytes()
            if command[1] == "check":
                self.assertEqual(command[1:], ["check", "--no-cache", "src"])
                status = exits[len(calls)]
                calls.append((cwd, source))
            else:
                self.assertEqual(command[1:], ["report", "--no-cache", "src/Lib.antt"])
                self.assertEqual((cwd, source), calls[-1])
                self.assertNotIn(cwd, self.report_roots)
                self.report_roots.append(cwd)
                index = len(calls) - 1
                self.assertIn(exits[index], (0, 1))
                status = (report_exits or exits)[index]
                doc = control if index else candidate
                if doc is None:
                    refusal = "has-holes" if index else "rejected"
                    doc = report("admitted" if exits[index] == 0 else refusal)
                stdout.write(doc if isinstance(doc, bytes) else json.dumps(doc).encode())
            if status == "timeout":
                raise subprocess.TimeoutExpired(command, timeout)
            return subprocess.CompletedProcess(command, status)

        out, err = io.StringIO(), io.StringIO()
        with (patch.object(subprocess, "run", fake), contextlib.redirect_stdout(out),
              contextlib.redirect_stderr(err)):
            code = demo.main([str(demo.DEMO / reply), "--antt", __file__])
        self.assertEqual(template.read_bytes(), before)
        self.assertTrue(all(not path.exists() for path, _ in calls))
        self.assertEqual(err.getvalue(), "")
        response = json.loads(out.getvalue())
        self.assertEqual(set(response), {"demo_status"})
        if code == 2:
            self.assertIn(response["demo_status"], ("unverified", "checker_error", "control_failed"))
        return code, response["demo_status"], calls

    def test_exact_edit_and_negative_control(self):
        code, status, calls = self.run_demo([0, 1])
        self.assertEqual((code, status), (0, "demo_checked"))
        self.assertNotEqual(calls[0][0], calls[1][0])
        self.assertEqual(self.report_roots, [root for root, _ in calls])
        source = (demo.DEMO / "project/src/Lib.antt").read_bytes()
        self.assertEqual([content for _, content in calls],
                         [source.replace(b"{{PROOF}}", x) for x in (b"(flag)", b"(?)")])

    def test_no_verdict_on_unexpected_exit_or_timeout(self):
        for exits in ([0, 0], [0, 2], [0, 3], [3], [-1], ["timeout"], [0, "timeout"]):
            with self.subTest(exits=exits):
                self.assertEqual(self.run_demo(exits)[0], 2)
        for reports in ([1, 1], [0, 0], [3, 1], ["timeout", 1], [0, "timeout"]):
            with self.subTest(reports=reports):
                self.assertEqual(self.run_demo(report_exits=reports)[0], 2)

    def test_refusal_and_bad_response(self):
        self.assertEqual(self.run_demo([1])[:2], (1, "refused"))
        self.assertEqual(self.run_demo([], "proposal.json"), (2, "unverified", []))
        refused = report("rejected")
        refused["declarations"][0]["errors"] = []
        self.assertEqual(self.run_demo([1], candidate=refused)[0], 2)
        for kind in ("ResourceLimit", "Internal", "Unknown"):
            doc = report("rejected")
            doc["declarations"][0]["errors"][0]["kind"] = kind
            self.assertEqual(self.run_demo([1], candidate=doc)[0], 2)

    def test_exits_alone_and_malformed_reports(self):
        valid = json.dumps(report("admitted")).encode()
        for raw in (b"", b"\xff", b"{", b"{}", b'{"caught":[],' + valid[1:],
                    valid + b" " * (8 * 1024 * 1024)):
            with self.subTest(size=len(raw)):
                self.assertEqual(self.run_demo(candidate=raw)[0], 2)
        self.assertEqual(self.run_demo(control=b"")[0], 2)

    def test_admission_requires_fresh_clean_kernel_evidence(self):
        for field, value in (
            ("file", "other.antt"), ("verdict", "rejected:user"), ("caught", [{}]),
            ("origin", "from cache"), ("module", "other"), ("axioms", ["A"]),
            ("axioms_reached", ["A"]), ("axioms_not_accepted", ["A"]),
            ("elaborated_this_run", False), ("reused_declarations", 1), ("declarations", []),
            ("trust", {"clean": True}), ("holes", {"declarations": False, "goals": 0}),
        ):
            with self.subTest(field=field):
                self.assertEqual(self.run_demo(candidate=report("admitted") | {field: value})[0], 2)
        for section, fields in (
            ("trust", {"clean": False, "assumed": ["X"], "native_extensions": ["X"],
                       "interfaces": {"linked": True}, "elaboration_from_cache": ["X"],
                       "on_trust": ["X"], "on_trust_elsewhere": 1}),
            ("declarations", {"name": "different", "reused": True, "assumed": True,
                              "signature": "rejected", "depends_on_axioms": ["A"],
                              "depends_on_refused": ["X"],
                              "kind": "data", "status": "rejected",
                              "depends_on_holes": ["X"], "depends_on_unadmitted": ["X"],
                              "clauses_unconfirmed": True, "kernel_checked": False,
                              "kernel": {"name": "other.chooseFlag"}}),
        ):
            for field, value in fields.items():
                with self.subTest(section=section, field=field):
                    doc = report("admitted")
                    target = doc["trust"] if section == "trust" else doc["declarations"][0]
                    target[field] = value
                    self.assertEqual(self.run_demo(candidate=doc)[0], 2)

    def test_control_requires_the_exact_hole(self):
        for probe in ({}, {"probe": {"name": "hint"}}):
            doc = report("has-holes")
            goal = doc["declarations"][0]["goals"][0]
            del goal["probe"]
            goal.update(probe)
            self.assertEqual(self.run_demo(control=doc)[0], 2)
        with self.subTest(control="ordinary refusal"):
            self.assertEqual(self.run_demo(control=report("rejected"))[0], 2)
        for key, value in (("start", [2, 28]), ("end", [2, 31]), ("bytes", [83, 84])):
            with self.subTest(key=key):
                doc = report("has-holes")
                doc["declarations"][0]["goals"][0]["span"][key] = value
                self.assertEqual(self.run_demo(control=doc)[0], 2)
