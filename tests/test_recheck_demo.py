"""Process doubles exercise orchestration only. No proof is checked here."""
import contextlib
import io
import json
import subprocess
import unittest
from pathlib import Path
from unittest.mock import patch

from app import recheck_demo as demo


# Output of antt-core --kernel both --show flagdemo.chooseFlag objects.
CORE_OK = """kernel: new
"objects": 1 module checked; not checked: 0 files with statements alone, 0 second files with the same items; not read: 0 other files
kernel: proved
"objects": 1 module checked; not checked: 0 files with statements alone, 0 second files with the same items; not read: 0 other files
checked: 3 items
native extensions enabled: none; items that took an answer from native code: 0

"flagdemo.chooseFlag" : (Item : Type 0) \u2192 Item \u2192 Item \u2192 Item
-- it rests on 2 other items; items that took an answer from native code: 0; axioms: none
passed
""".encode()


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
                 report_exits=None, both=False, artifact=b"demo object", build_exit=0,
                 core_exit=0, core_stdout=CORE_OK, core_stderr=b"", mutate=None):
        self.extra = []
        private_paths = []
        calls = []
        self.report_roots = []
        template = demo.DEMO / "project/src/Lib.antt"
        before = template.read_bytes()

        def fake(command, *, cwd, timeout, stdout, **kwargs):
            self.assertGreater(timeout, 0)
            path = cwd / "src/Lib.antt"
            self.assertTrue(path.is_file())
            source = path.read_bytes()
            if command[1] == "--kernel":
                self.assertEqual(self.extra, ["build"])
                self.extra.append("core")
                self.assertEqual(Path(command[0]), Path(demo.__file__).resolve())
                self.assertEqual(command[1:], ["--kernel", "both", "--show", "flagdemo.chooseFlag", "objects"])
                self.assertEqual((stdout, kwargs["stderr"]), (subprocess.PIPE, subprocess.PIPE))
                self.assertEqual(cwd, private_paths[0])
                self.assertEqual(source, calls[0][1])
                objects = cwd / "objects"
                self.assertTrue(objects.is_dir())
                self.assertEqual(list(objects.iterdir()), [objects / "flagdemo.oantt"])
                self.assertEqual((objects / "flagdemo.oantt").read_bytes(), artifact)
                if mutate == "core":
                    path.write_bytes(b"changed")
                return subprocess.CompletedProcess(command, core_exit, core_stdout, core_stderr)
            self.assertEqual(Path(command[0]), Path(__file__).resolve())
            if command[1:] == ["check", "src"]:
                self.assertTrue(both)
                self.assertEqual(self.extra, [])
                self.extra.append("build")
                self.assertEqual(len(calls), 2)
                self.assertEqual(self.report_roots, [root for root, _ in calls])
                self.assertNotIn(cwd, self.report_roots)
                self.assertEqual(source, before.replace(b"{{PROOF}}", b"(flag)"))
                self.assertEqual(json.loads((cwd / "antt-project.json").read_bytes()), {"name": "flagdemo"})
                cache = Path(kwargs["env"]["ANTT_CACHE_DIR"])
                self.assertTrue(cache.is_absolute())
                self.assertIn(cwd.resolve(), cache.resolve().parents)
                cache.mkdir(parents=True, exist_ok=True)
                self.assertEqual(list(cache.iterdir()), [])
                private_paths.extend([cwd, cache])
                records = cache / "records"
                records.mkdir()
                (records / "flagdemo.decls.oantt").write_bytes(b"declarations only")
                if artifact is not None:
                    (cache / "flagdemo.oantt").write_bytes(artifact)
                if mutate == "build":
                    path.write_bytes(b"changed")
                return subprocess.CompletedProcess(command, build_exit)
            self.assertEqual(self.extra, [])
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
            args = [str(demo.DEMO / reply), "--antt", __file__]
            if both:
                args.extend(["--antt-core", demo.__file__])
            code = demo.main(args)
        self.assertTrue(all(not path.exists() for path in private_paths))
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

    def test_both_kernels_use_only_the_fresh_candidate_object(self):
        self.assertEqual(self.run_demo(both=True)[:2], (0, "demo_checked_both"))
        self.assertEqual(self.extra, ["build", "core"])

    def test_both_kernels_require_candidate_and_control_first(self):
        for options, expected in (
            ({"reply": "proposal.json"}, (2, "unverified")),
            ({"exits": [1]}, (1, "refused")),
            ({"exits": [3]}, (2, "checker_error")),
            ({"exits": [0, 3]}, (2, "control_failed")),
            ({"control": report("rejected")}, (2, "unverified")),
        ):
            with self.subTest(expected=expected):
                self.assertEqual(self.run_demo(both=True, **options)[:2], expected)
                self.assertEqual(self.extra, [])

    def test_no_core_call_without_a_valid_build(self):
        for options in ({"artifact": None}, {"artifact": b""}, {"build_exit": 1}, {"mutate": "build"}):
            with self.subTest(options=options):
                self.assertEqual(self.run_demo(both=True, **options)[:2], (2, "unverified"))
                self.assertEqual(self.extra, ["build"])

    def test_both_kernels_require_consistent_evidence(self):
        lines = CORE_OK.splitlines(keepends=True)
        for options in (
            {"core_exit": 1}, {"mutate": "core"}, {"core_stderr": b"conflicting verdict"},
            {"core_stdout": b""}, {"core_stdout": b"".join(lines[2:])},
            {"core_stdout": b"".join(lines[:2] + lines[4:])},
            {"core_stdout": CORE_OK.replace(lines[7], b"")},
            {"core_stdout": CORE_OK.replace(b"flagdemo.chooseFlag", b"flagdemo.other")},
            {"core_stdout": CORE_OK.replace(b"axioms: none", b"axioms: unsafe")},
            {"core_stdout": CORE_OK.replace(b"1 module checked", b"0 modules checked", 1)},
            {"core_stdout": CORE_OK.removesuffix(b"passed\n")},
            {"core_stdout": CORE_OK + b"failed\n"},
        ):
            with self.subTest(options=options):
                self.assertEqual(self.run_demo(both=True, **options)[:2], (2, "unverified"))
                self.assertEqual(self.extra, ["build", "core"])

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
