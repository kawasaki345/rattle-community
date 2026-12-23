"""Rattle Community tests for the public AnTT report projection."""

import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from integration.adapters import diagnostics, exchange


ROOT = Path(__file__).resolve().parents[2]
FIXTURES = ROOT / "antt" / "fixtures" / "surface"
HOLE = FIXTURES / "report" / "AHoleUnderUnfolding.report.json"
EMPTY = FIXTURES / "accept" / "cubical" / "DeadComponent.report.json"


def diagnostic(category, line, column):
    return {"version": "v1", "category": category, "line": line, "column": column}


def error(kind):
    return {
        "kind": kind,
        "message": "TypeMismatch ? private text",
        "span": {"file": "private.antt", "start": [1, 3], "end": [1, 4], "bytes": [2, 3]},
    }


def report(*errors):
    return {
        "file": "private.antt",
        "modules": [],
        "stopped": None,
        "declarations": [{"goals": [], "obligations": [], "errors": list(errors)}],
    }


class DiagnosticTests(unittest.TestCase):
    def test_upstream_examples(self):
        cases = {
            "report/AHoleWhereATypeIsWritten": [
                diagnostic("hole", 17, 17), diagnostic("hole", 18, 7),
                diagnostic("hole", 20, 14), diagnostic("hole", 20, 18),
                diagnostic("hole", 23, 20), diagnostic("hole", 26, 23),
                diagnostic("hole", 29, 27), diagnostic("hole", 30, 7),
                diagnostic("hole", 35, 29), diagnostic("hole", 36, 7),
                diagnostic("hole", 38, 21), diagnostic("type", 39, 11),
                diagnostic("hole", 42, 13),
            ],
            "reject/core/ConstructorMisfitUndetermined": [diagnostic("type", 28, 21)],
            "reject/core/DependsOnUnadmitted": [diagnostic("hole", 12, 9), diagnostic("other", 15, 9)],
            "reject/core/NumeralWithoutType": [diagnostic("type", 14, 13)],
            "reject/core/UnsolvedImplicit": [diagnostic("type", 31, 16)] * 2,
        }
        for name, expected in cases.items():
            with self.subTest(name=name):
                source = json.loads((FIXTURES / (name + ".report.json")).read_bytes())
                self.assertEqual(diagnostics.normalize(source), expected)

    def test_surface_goldens_match_schema(self):
        for path in FIXTURES.rglob("*.report.json"):
            with self.subTest(path=path.name):
                source = json.loads(path.read_bytes())
                expected = sum(len(d[key]) for d in source["declarations"]
                               for key in ("goals", "obligations", "errors"))
                result = diagnostics.normalize(source)
                self.assertEqual(len(result), expected + (source["stopped"] is not None))
                for item in result:
                    exchange.validate("diagnostic", item)

    def test_only_structured_kind_and_location_matter(self):
        for kind, category in (("Scope", "scope"), ("ResourceLimit", "limit"),
                               ("Parse", "parse"), ("Layout", "parse"),
                               ("ExpectedType", "type"), ("NewKind", "other")):
            with self.subTest(kind=kind):
                item = error(kind)
                expected = [diagnostic(category, 1, 3)]
                self.assertEqual(diagnostics.normalize(report(item)), expected)
                stopped = dict(report(), declarations=[], stopped=item, verdict="accepted")
                self.assertEqual(diagnostics.normalize(stopped), expected)
        self.assertEqual(diagnostics.normalize(dict(report(), verdict="rejected:user")), [])

    def test_reject_malformed_structure(self):
        for bad in (None, [], {}, dict(report(), file=""), dict(report(), modules=[{}]),
                    dict(report(), declarations={}), dict(report(), declarations=[{}]),
                    dict(report(), stopped=[]), dict(report(), errors=[error("Parse")]),
                    report(None), report({}), report(error([])), report(error(" "))):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                diagnostics.normalize(bad)
        for key in ("errors", "goals", "obligations"):
            for invalid in (None, {}, [None], [{"kind": "Parse"}]):
                source = report()
                source["declarations"][0][key] = invalid
                with self.subTest(key=key, invalid=invalid), self.assertRaises(ValueError):
                    diagnostics.normalize(source)

    def test_reject_invalid_locations(self):
        for key, value in (("start", [0, 1]), ("start", [True, 2]), ("start", [1.0, 3]),
                           ("start", ["1", 2]), ("start", [1]), ("start", [1, 2, 3]),
                           ("start", [1, 1000001]), ("end", [1, 2]), ("end", None),
                           ("bytes", [4, 2]), ("bytes", [-1, 2]), ("file", "other.antt")):
            item = error("Scope")
            item["span"][key] = value
            with self.subTest(key=key, value=value), self.assertRaises(ValueError):
                diagnostics.normalize(report(item))
        stopped = dict(error("Parse"), span={"file": "private.antt", "handle": 1})
        with self.assertRaises(ValueError):
            diagnostics.normalize(dict(report(), stopped=stopped))

    def cli(self, *args):
        return subprocess.run(
            [sys.executable, "-B", "-m", "integration.adapters.diagnostics", *args],
            cwd=ROOT, capture_output=True, text=True, timeout=15,
        )

    def test_cli_strips_unmapped_kind_and_free_text(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "private.json"
            path.write_text(json.dumps(report(error("PrivateKind"))), encoding="utf-8")
            result = self.cli(path)
            self.assertEqual((result.returncode, result.stderr), (0, ""))
            self.assertEqual(json.loads(result.stdout), [diagnostic("other", 1, 3)])

    def test_cli_public_files(self):
        for path, expected in ((HOLE, [diagnostic("hole", 24, 14)]), (EMPTY, [])):
            with self.subTest(path=path.name):
                result = self.cli(path)
                self.assertEqual((result.returncode, result.stderr), (0, ""))
                self.assertEqual(json.loads(result.stdout), expected)

    def test_cli_failure_withholds_paths_and_partial_results(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "private.json"
            invalid = json.dumps(report(error("Scope"), {"kind": "Parse"})).encode()
            valid = json.dumps(report()).encode()
            for raw in (None, b"\xff", b"{", invalid, b'{"file":"duplicate",' + valid[1:],
                        b'{"extra":NaN,' + valid[1:]):
                if raw is not None:
                    path.write_bytes(raw)
                result = self.cli(path)
                self.assertEqual((result.returncode, result.stdout, result.stderr),
                                 (2, "", '{"error": "report rejected"}\n'))
            result = self.cli(path, "private-extra")
            self.assertEqual((result.returncode, result.stdout, result.stderr),
                             (2, "", '{"error": "report rejected"}\n'))
