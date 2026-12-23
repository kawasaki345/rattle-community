"""Public contract tests. No native tools, external projects or model calls."""

import contextlib
import hashlib
import io
import json
from pathlib import Path
import shutil
import tempfile
import unittest

from integration.adapters import exchange


EXAMPLES = Path(__file__).resolve().parents[1] / "examples"


class ExchangeTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.base = Path(directory.name) / "demo"
        shutil.copytree(EXAMPLES, self.base)
        self.task = self.base / "task.json"
        self.result = self.base / "result.json"
        self.proposal = self.base / "proposal.json"
        self.template = self.base / "project/src/Lib.antt"
        self.data = json.loads(self.task.read_bytes())
        self.reply = json.loads(self.result.read_bytes())

    def cli(self, *args, code=0):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            self.assertEqual(exchange.main([str(a) for a in args]), code)
        if code:
            self.assertEqual(out.getvalue(), "")
            self.assertEqual(json.loads(err.getvalue()), {"error": "exchange rejected"})
        else:
            self.assertEqual(err.getvalue(), "")
            return json.loads(out.getvalue())

    def test_three_schemas(self):
        diag = json.loads((self.base / "diagnostic.json").read_bytes())
        self.assertEqual(diag, self.data["diagnostic"])
        for kind, obj in (("task", self.data), ("result", self.reply), ("diagnostic", diag)):
            with self.subTest(kind=kind):
                schema = exchange.SCHEMAS[kind]
                schema.validate(obj)
                self.assertFalse(schema.is_valid(dict(obj, version="v2")))
                self.assertFalse(schema.is_valid(dict(obj, log="extra")))
                for field in obj:
                    self.assertFalse(schema.is_valid({k: v for k, v in obj.items() if k != field}))

    def test_version_and_identity(self):
        for key, bad in (("source_commit", "HEAD"), ("toolchain_version", "latest"),
                         ("antt_version", "0.0"), ("compiler_version", 1),
                         ("task_id", ""), ("project_id", "../other")):
            with self.subTest(key=key), self.assertRaises(ValueError):
                exchange.validate("task", dict(self.data, **{key: bad}))

    def test_no_paths_or_extra_edits(self):
        region = self.data["allowed_edit_region"]
        for edits in ({"file": "../Lib.antt"}, {"file": "C:/Lib.antt"},
                      {"file": "src/lib.rt"}, {"marker": "{{PROOF}}{{PROOF}}"},
                      {"marker": "?"}, {"extra": "all"}, {"template_sha256": "a"}):
            with self.subTest(edits=edits), self.assertRaises(ValueError):
                exchange.validate("task", dict(self.data, allowed_edit_region=dict(region, **edits)))

    def test_template_changed_or_bad_marker(self):
        self.template.write_bytes(b"changed = {{PROOF}}\n")
        self.cli("export", self.task, code=2)
        for bad in [b"none", b"x = {{PROOF}}\ny = {{PROOF}}", b"-- {{PROOF}}", b"\xff"]:
            self.template.write_bytes(bad)
            self.data["allowed_edit_region"]["template_sha256"] = hashlib.sha256(bad).hexdigest()
            self.task.write_text(json.dumps(self.data), encoding="utf-8")
            self.cli("export", self.task, code=2)

    def test_key_prefix_boundary(self):
        exchange.validate("task", dict(self.data, task_id="task-1"))
        with self.assertRaises(ValueError):
            exchange.validate("task", dict(self.data, task_id="sk-dummy"))

    def test_sensitive_text_withheld(self):
        for field, sample in [("context", "api key dummy"), ("goal", "Password"),
                              ("goal", "Test /tmp/example"), ("context", "value\n"),
                              ("family", "secret"), ("project_id", "bearer")]:
            self.task.write_text(json.dumps(dict(self.data, **{field: sample})), encoding="utf-8")
            self.cli("export", self.task, code=2)

    def test_native_manifest(self):
        manifest = self.cli("export", self.task)
        self.assertEqual(set(manifest), {"task", "checker"})
        self.assertEqual(manifest["checker"], dict(kind="antt", root="project",
                                                  file="src/Lib.antt", target="src", timeout=300))
        self.assertEqual(manifest["task"], dict(
            id=self.data["task_id"], project=self.data["project_id"], family=self.data["family"],
            goal=self.data["goal"], context=self.data["context"],
            revision=f"v1/{self.data['source_commit']}/0.1.0/0.2.0/0.3.0"))

    def test_round_trip_leaves_sources_alone(self):
        def snapshot():
            return {p: p.read_bytes() for p in self.base.rglob("*") if p.is_file()}
        before = snapshot()
        result = self.cli("wrap", self.task, self.proposal)
        self.assertEqual(result, self.cli("review", self.task, self.result))
        self.assertEqual(result["validation_result"], "unverified")
        self.assertEqual(result["candidate_proof"], "flag")
        self.assertEqual(snapshot(), before)

    def test_mismatched_result(self):
        for key, changed in (("task_id", "other"), ("project_id", "new"), ("family", "alt"),
                             ("source_commit", "a"*40), ("toolchain_version", "1.2.3"),
                             ("compiler_version", "3.2.1"), ("antt_version", "0.0.1"),
                             ("goal", "Other"), ("context", "Unrelated"),
                             ("diagnostic", dict(self.data["diagnostic"], line=42)),
                             ("allowed_edit_region", dict(self.data["allowed_edit_region"],
                                                          template_sha256="b"*64))):
            task = dict(self.data, **{key: changed})
            exchange.validate("task", task)
            self.result.write_text(json.dumps(dict(self.reply, task=task)), encoding="utf-8")
            self.cli("review", self.task, self.result, code=2)

    def test_reject_proposals_without_writing(self):
        before = self.template.read_bytes()
        for bad in ["?", None, "flag\n", "x = y", "--", "axiom", "sorry", "admit", "token",
                    "f ()", "(x", "x)(", "x"*2049, "../secret"]:
            self.proposal.write_text(json.dumps({"proof": bad}), encoding="utf-8")
            self.cli("wrap", self.task, self.proposal, code=2)
        for bad in [b'{"proof":"x","proof":"y"}', b'{"proof":"flag","verified":true}',
                    b'{"proof":"\xff"}', br'{"proof":"\ud800"}', b"[" * 65537, b"[]"]:
            self.proposal.write_bytes(bad)
            self.cli("wrap", self.task, self.proposal, code=2)
        self.assertEqual(self.template.read_bytes(), before)

    def test_metrics_and_verdict(self):
        measured = dict(self.reply, execution_time_ms=0, tokens=0, cost_usd=0.5)
        exchange.validate("result", measured)
        for key in ("tokens", "execution_time_ms", "cost_usd"):
            self.assertIsNone(self.reply[key])
            for bad in (-1, False, float("nan"), float("inf")):
                self.result.write_text(json.dumps(dict(measured, **{key: bad})), encoding="utf-8")
                self.cli("review", self.task, self.result, code=2)
        for changes in ({"validation_result": "pass"}, {"verified": True}, {"candidate_proof": "axiom"}):
            self.result.write_text(json.dumps(dict(measured, **changes)), encoding="utf-8")
            self.cli("review", self.task, self.result, code=2)
