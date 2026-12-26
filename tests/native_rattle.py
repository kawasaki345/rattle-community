"""Check the bootstrapped main compiler against the upstream errors_test fixtures.

Run from the repository root with unittest discovery. RATTLE_ROOT may point to
a trusted, fully bootstrapped rattle/ directory on a Linux filesystem.
"""

import os
from pathlib import Path
import re
import subprocess
import tempfile
import unittest

from app.rattle_diagnostics import parse


ROOT = Path(os.environ.get("RATTLE_ROOT", Path(__file__).resolve().parents[1] / "rattle")).resolve()
COMPILER = ROOT / "build/rattle"
STAGE = ROOT / "build/stage5"
ERRORS = ROOT / "tests/errors"
UNLOCATED = {"modules/missing_module.stderr", "modules/repeated_module.stderr"}
RUST_LINKS = {"bindings/names.rt", "bodies.rt", "dialect/reprs.rs", "guesses.rt", "patterns.rt"}


class NativeRattleTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.work = Path(temp.name)
        self.deps = []
        for name in ("core", "std"):
            self.add_dependency(STAGE / f"{name}.interface", STAGE / f"{name}.codegen-interface")

    def add_dependency(self, interface, layout):
        for path in (interface, layout):
            self.assertTrue(path.is_file() and path.stat().st_size > 0, path)
        self.deps.extend(["--interface", interface, "--codegen-interface", layout])

    def test_frontend_errors(self):
        # Build the third dependency as a positive control before testing refusals.
        interface, layout = self.work / "low.rti", self.work / "low.rtc"
        low = subprocess.run(
            [COMPILER, "interface", "--crate-name", "low", "--output", interface,
             "--codegen-output", layout, *self.deps, "tests/language/linked/low/src/lib.rt"],
            cwd=ROOT, capture_output=True, timeout=60,
        )
        self.assertEqual(low.returncode, 0)
        self.assertEqual(low.stderr, b"")
        self.add_dependency(interface, layout)

        # Like tests/defs.bzl, run from the source folder to preserve printed paths.
        sources = sorted(p for p in ERRORS.rglob("*") if p.suffix in (".rt", ".rs"))
        goldens = set(ERRORS.rglob("*.stderr"))
        self.assertEqual(len(sources), 286)
        self.assertEqual(len(goldens), len(sources))
        self.assertEqual({p.with_suffix(".stderr") for p in sources}, goldens)
        count = 0
        unlocated = set()
        for source in sources:
            golden = source.with_suffix(".stderr")
            name = golden.relative_to(ERRORS).as_posix()
            with self.subTest(fixture=name):
                # Git with core.symlinks=false stores the target name as text.
                # Recognize only the exact five tracked links, never arbitrary paths.
                relative = source.relative_to(ERRORS)
                if relative.as_posix() in RUST_LINKS and not source.is_symlink():
                    target = ROOT / "third_party/rust/tests/errors" / relative
                    self.assertEqual(source.read_bytes(), os.fsencode(os.path.relpath(target, source.parent)))
                    self.assertTrue(target.is_file())
                    source = target
                output = self.work / "app.object"
                result = subprocess.run(
                    [COMPILER, "object", "--baseline", "--crate-name", "app", "--output", output,
                     *self.deps, source.name],
                    cwd=source.parent, capture_output=True, timeout=30,
                )
                self.assertEqual(result.returncode, 1)
                self.assertFalse(output.exists())
                expected = golden.read_bytes()
                self.assertEqual(result.stderr, expected)
                text = result.stderr.decode("utf-8")
                if name in UNLOCATED:
                    with self.assertRaises(ValueError):
                        parse(text)
                    unlocated.add(name)
                    continue
                # Derive positions independently from primary arrows in the pinned text.
                locations = [
                    {"line": int(line), "column": int(column)}
                    for line, column in re.findall(rb"^ +--> .+:(\d+):(\d+)$", expected, re.MULTILINE)
                ]
                self.assertTrue(locations)
                self.assertEqual(parse(text), {"count": len(locations), "diagnostics": locations})
                count += len(locations)
        self.assertEqual(unlocated, UNLOCATED)
        self.assertEqual(count, 999)
