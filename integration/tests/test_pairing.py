"""Pair public synthetic replies with the entire validated task, without a checker."""

import contextlib
import hashlib
import io
import json
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest.mock import patch

from integration.adapters import exchange


EXAMPLES = Path(__file__).resolve().parents[1] / "examples"


def digest(task):
    encoded = json.dumps(task, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(encoded.encode("utf-8")).hexdigest()


class PairingTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = shutil.copytree(EXAMPLES, Path(tmp.name) / "demo")
        self.task = self.base / "task.json"
        self.reply = self.base / "reply.json"
        self.data = json.loads(self.task.read_bytes())
        self.response = dict(version="paired-v1", request_sha256=digest(self.data), proof="flag")
        self.reply.write_text(json.dumps(self.response), encoding="utf-8")

    def cli(self, *args, code=0):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            self.assertEqual(exchange.main(list(map(str, args))), code)
        if code:
            self.assertEqual(out.getvalue(), "")
            self.assertEqual(json.loads(err.getvalue()), {"error": "exchange rejected"})
        else:
            self.assertEqual(err.getvalue(), "")
            return json.loads(out.getvalue())

    def test_opt_in_round_trip_matches_legacy_files(self):
        manifest = exchange.export(self.task)
        self.assertEqual(set(manifest), {"task", "checker"})
        self.assertEqual(self.cli("request", self.task), {
            "version": "paired-v1", "request_sha256": digest(self.data), "manifest": manifest,
        })
        proposal = self.base / "proposal.json"
        result = self.cli("receive", self.task, self.reply)
        self.assertEqual(result, exchange.wrap(self.task, proposal))
        self.assertEqual(result, json.loads((self.base / "result.json").read_bytes()))
        self.assertEqual(result["validation_result"], "unverified")
        self.cli("receive", self.task, proposal, code=2)
        self.cli("wrap", self.task, self.reply, code=2)

    def test_digest_uses_sorted_utf8_independent_of_input_format(self):
        self.data["goal"] = "Item → Item"
        self.task.write_text(json.dumps(self.data, indent=4), encoding="utf-8")
        request = exchange.request(self.task)
        self.assertEqual(request["request_sha256"], digest(self.data))
        reordered = dict(reversed(self.data.items()))
        self.task.write_text(json.dumps(reordered, ensure_ascii=False), encoding="utf-8")
        self.assertEqual(exchange.request(self.task), request)

    def test_swapped_replies_rejected_even_when_manifests_match(self):
        other = self.base / "other.json"
        other_data = dict(self.data, diagnostic=dict(self.data["diagnostic"], line=7))
        other.write_text(json.dumps(other_data), encoding="utf-8")
        first, second = exchange.request(self.task), exchange.request(other)
        self.assertEqual(first["manifest"], second["manifest"])
        self.assertNotEqual(first["request_sha256"], second["request_sha256"])
        other_reply = self.base / "other-reply.json"
        response = dict(self.response, request_sha256=second["request_sha256"], proof="fallback")
        other_reply.write_text(json.dumps(response), encoding="utf-8")
        self.assertEqual(exchange.receive(self.task, self.reply)["candidate_proof"], "flag")
        self.assertEqual(exchange.receive(other, other_reply)["candidate_proof"], "fallback")
        self.cli("receive", self.task, other_reply, code=2)
        self.cli("receive", other, self.reply, code=2)

    def test_envelope_is_closed_and_versioned(self):
        for field in self.response:
            with self.subTest(missing=field):
                incomplete = {k: v for k, v in self.response.items() if k != field}
                self.reply.write_text(json.dumps(incomplete), encoding="utf-8")
                self.cli("receive", self.task, self.reply, code=2)
        for change in ({"version": "v1"}, {"verified": True}, {"manifest": {}}):
            with self.subTest(change=change):
                self.reply.write_text(json.dumps(self.response | change), encoding="utf-8")
                self.cli("receive", self.task, self.reply, code=2)

    def test_invalid_digests_and_proofs_are_not_echoed(self):
        valid = self.response["request_sha256"]
        for field, values in (
            ("request_sha256", [valid.upper(), valid[:-1], valid + "\n", "g" * 64, None, 1, []]),
            ("proof", [None, "", "?", "admit", "token", "x = y", "flag\n", "f ()"]),
        ):
            for value in values:
                with self.subTest(field=field, value=value):
                    self.reply.write_text(json.dumps(self.response | {field: value}), encoding="utf-8")
                    self.cli("receive", self.task, self.reply, code=2)

    def test_duplicate_keys_rejected_even_if_last_value_matches(self):
        self.reply.write_text('{"proof":"other",' + json.dumps(self.response)[1:], encoding="utf-8")
        self.cli("receive", self.task, self.reply, code=2)
        self.reply.write_text(json.dumps(self.response), encoding="utf-8")
        duplicate = json.dumps(self.data).replace('"line":', '"line": 7, "line":')
        self.task.write_text(duplicate, encoding="utf-8")
        self.cli("request", self.task, code=2)
        self.cli("receive", self.task, self.reply, code=2)

    def test_both_operations_validate_template(self):
        (self.base / "project/src/Lib.antt").write_bytes(b"changed")
        self.cli("request", self.task, code=2)
        self.cli("receive", self.task, self.reply, code=2)

    def test_single_validated_task_read_per_operation(self):
        with patch.object(exchange, "read_task", wraps=exchange.read_task) as read:
            exchange.request(self.task)
            read.assert_called_once_with(self.task)
            read.reset_mock()
            exchange.receive(self.task, self.reply)
            read.assert_called_once_with(self.task)
