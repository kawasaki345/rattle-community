"""Check AnTT project cache reuse and invalidation with a public synthetic import."""

import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
ANTT = Path(os.environ.get("ANTT_BIN_DIR", ROOT / "antt/target/debug")).resolve() / "antt"
MODULES = {"sample", "sample.Pick", "sample.Client"}
PICK = "abbrev pub Choose : Type 0 → Type 0 → Type 0\nChoose a b = a\n"
CLIENT = """\
from sample.Pick use Choose
chosen : (L R : Type 0) → L → Choose L R
chosen L R value = value
"""


class NativeCacheTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.project = Path(temporary.name)
        self.cache = self.project / "cache"
        src = self.project / "src"
        src.mkdir()
        (self.project / "antt-project.json").write_text('{"name":"sample"}', encoding="utf-8")
        (src / "Lib.antt").write_text("pub mod Pick\npub mod Client\n", encoding="utf-8")
        self.pick = src / "Pick.antt"
        self.pick.write_text(PICK, encoding="utf-8")
        self.client = src / "Client.antt"
        self.client.write_text(CLIENT, encoding="utf-8")

    def report(self, *, loaded=frozenset(), reject=False, no_cache=False):
        flags = ["--no-cache"] if no_cache else []
        result = subprocess.run(
            [ANTT, "report", *flags, "-j", "1", "src"],
            cwd=self.project, env={**os.environ, "ANTT_CACHE_DIR": str(self.cache)},
            capture_output=True, timeout=90,
        )
        expected = 1 if reject else 0
        self.assertEqual(result.returncode, expected)
        doc = json.loads(result.stdout)
        self.assertEqual(doc["exit_status"], expected)
        self.assertEqual(doc["verdict"], "rejected:user" if reject else "accepted")
        self.assertEqual(doc["caught"], [])
        self.assertIsNone(doc["cache_write_failure"])
        self.assertEqual(self.client.read_text(encoding="utf-8"), CLIENT)

        trust = doc["trust"]
        self.assertIs(trust["clean"], not loaded)
        self.assertEqual(trust["assumed"], [])
        self.assertEqual(trust["native_extensions"], [])
        self.assertEqual(trust["on_trust_by_module"], [])
        # The checker can also list built-in modules such as Prim.Derive.
        cached = set(trust.get("elaboration_from_cache", []))
        if loaded:
            self.assertEqual(cached & MODULES, loaded)
        else:
            self.assertFalse(cached)

        self.assertCountEqual([m["name"] for m in doc["modules"]], MODULES)
        modules = {m["name"]: m for m in doc["modules"]}
        for name, row in modules.items():
            rejected = reject and name == "sample.Client"
            self.assertIsNone(row["stopped"], name)
            self.assertEqual(row["counts"]["admitted"], 0 if name == "sample" or rejected else 1, name)
            self.assertEqual(row["verdict"], "rejected:user" if rejected else "accepted", name)
            self.assertIs(row["elaborated_this_run"], name not in loaded, name)
            self.assertIs(row["kernel_checked"], name not in loaded and not rejected, name)
            self.assertEqual(row["came"], "loaded" if name in loaded else "elaborated", name)
            self.assertEqual(row["reused_declarations"], 0, name)
        self.assertEqual(modules["sample.Client"]["leads_to"], ["sample.Pick"])
        return modules

    def test_import_body_change(self):
        cold = self.report()
        for name in MODULES:
            self.assertIs(cold[name]["checked_file"]["file_written"], True)
        self.assertTrue(any(self.cache.rglob("*.oantt")))
        self.report(loaded=MODULES)
        self.report(no_cache=True)

        # Keep the exported type and source length fixed. Choose L R now reduces to R.
        self.pick.write_text(PICK.replace("= a", "= b"), encoding="utf-8")
        edited = self.report(loaded={"sample"}, reject=True)
        for name in ("sample.Pick", "sample.Client"):
            self.assertEqual(edited[name]["checked_file"]["found"], "passed-over")
        fresh = self.report(no_cache=True, reject=True)
        for modules in (edited, fresh):
            client = modules["sample.Client"]
            self.assertEqual(client["counts"]["rejected"], 1)
            declaration, = client["declaration_reports"]
            self.assertEqual((declaration["name"], declaration["status"]), ("chosen", "rejected"))
            error, = declaration["errors"]
            self.assertEqual((error["kind"], error["span"]["start"]), ("TypeMismatch", [3, 20]))
