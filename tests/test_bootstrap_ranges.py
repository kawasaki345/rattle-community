"""Check saved Stage 0 leaf ranges without invoking a compiler or checker."""

import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from app.bootstrap_ranges import inspect_ranges


ROOT = Path(__file__).resolve().parents[1]
HEADER = (ROOT / "rattle/reference/stage0/imports").read_bytes()
REPORT = {"schema": 1, "status": "consistent", "crates": 2, "ranges": 3, "end": 9}
RAW = b"record {failures = []; skipped = []; definitions = []}\n"
VALUE = b"abbrev pub value : Translated\nvalue = "


def named(count):
    return b"record {failures = []; count = %d; own = empty; indexes = no_items}\n" % count


class RangeTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.work = self.root / "private-work"
        self.src = self.work / "src"
        self.src.mkdir(parents=True)
        self.manifest = self.root / "private-manifest"
        self.manifest.write_bytes(b"core private/lib.rt\napp other/lib.rt core\n")
        (self.work / "Ends").write_bytes("(0 ∷ 3 ∷ 7 ∷ 9 ∷ [])\n".encode())
        (self.work / "Crate_core").write_bytes(named(0))
        (self.work / "Crate_app").write_bytes(named(7))
        self.every = self.src / "Every.antt"
        self.every.write_bytes(HEADER + b"from Build.Crate_core use value as Crate_core\n"
                               b"from Build.Crate_app use value as Crate_app\n")
        self.lib = self.src / "Lib.antt"
        entries = [b"pub mod StepTogether0\n"]
        for start, end, crate in ((0, 3, "core"), (3, 7, "core"), (7, 9, "app")):
            seen = f"Seen_{crate}"
            name = f"Mir{start}"
            dep = f"from Build.{seen} use value as {seen}\n".encode()
            term = f"translate_batch {seen} {start} {end}\n".encode()
            (self.src / f"Step{name}.antt").write_bytes(HEADER + dep + VALUE + term)
            (self.work / name).write_bytes(RAW)
            (self.src / f"{name}.antt").write_bytes(HEADER + VALUE + RAW)
            entries.append(f"pub mod Step{name}\npub mod {name}\n".encode())
        self.lib.write_bytes(b"".join(reversed(entries)))

    def reject(self):
        with self.assertRaises((ValueError, OSError)):
            inspect_ranges(self.work, self.manifest)

    def test_whole_and_split_with_overwritten_dispatch(self):
        self.assertEqual(inspect_ranges(self.work, self.manifest), REPORT)
        (self.work / "calls").write_bytes(b"later assembly job\n")
        (self.work / "Ends").write_bytes("3 ∷ 7 ∷ 9 ∷ []\n".encode())
        (self.work / "Crate_core").rename(self.work / "LeftCrate_core")
        right = self.work / "RightCrate_core"
        self.reject()
        right.write_bytes(named(0))
        self.reject()
        (self.src / "Crate_core.antt").write_bytes(
            HEADER + b"from RattleStage0.Split use left_table, right_table, join_table\n"
            b"from Build.LeftCrate_core use value as LeftCrate_core\n"
            b"from Build.RightCrate_core use value as RightCrate_core\n"
            b"abbrev pub value : Named\nvalue = join_table LeftCrate_core RightCrate_core\n")
        self.assertEqual(inspect_ranges(self.work, self.manifest), REPORT)
        right.write_bytes(named(3))
        self.reject()
        right.write_bytes(named(0))
        (self.work / "Crate_core").write_bytes(named(0))
        self.reject()

    def test_invalid_endpoints_and_crate_boundaries(self):
        ends = self.work / "Ends"
        original = ends.read_bytes()
        for cuts in ("[]", "03 ∷ 7 ∷ 9 ∷ []", "3 ∷ 3 ∷ 7 ∷ 9 ∷ []", "3 ∷ 9 ∷ 7 ∷ []",
                     "3 ∷ 7 ∷ 9", "3 ∷ 7 ∷ 9 ∷ [] extra", "3 ∷ 7 ∷ 10 ∷ []"):
            with self.subTest(cuts=cuts):
                ends.write_bytes(cuts.encode() + b"\n")
                self.reject()
        ends.write_bytes(original)
        for count in (0, 3, 6, 9):
            with self.subTest(count=count):
                (self.work / "Crate_app").write_bytes(named(count))
                self.reject()

    def test_step_arguments_and_publication(self):
        step = self.src / "StepMir3.antt"
        data = step.read_bytes()
        for wrong in (data.replace(b"3 7", b"0 7"), data.replace(b"3 7", b"3 9"),
                      data.replace(b"Seen_core", b"Seen_app"), data.replace(b"Seen_core", b"Seen_app", 1)):
            with self.subTest(tail=wrong[-135:]):
                step.write_bytes(wrong)
                self.reject()
        step.write_bytes(data)
        (self.work / "Mir3").write_bytes(RAW.replace(b"; skipped", b";\n skipped").replace(
            b"definitions = []", b"definitions = [] {s = private}"))
        self.assertEqual(inspect_ranges(self.work, self.manifest), REPORT)
        module = self.src / "Mir3.antt"
        module.write_bytes(HEADER + VALUE + RAW.replace(b"definitions = []", b"definitions = stale"))
        self.reject()

    def test_missing_or_extra_files_and_registrations(self):
        for path in (self.work / "Mir0", self.src / "StepMir0.antt", self.src / "Mir0.antt"):
            with self.subTest(path=path.name):
                data = path.read_bytes()
                path.unlink()
                self.reject()
                path.write_bytes(data)
        entries = self.lib.read_bytes()
        for line in (b"pub mod Mir3\n", b"pub mod StepMir3\n"):
            for invalid in (entries.replace(line, b""), entries + line):
                with self.subTest(entries=invalid):
                    self.lib.write_bytes(invalid)
                    self.reject()
        self.lib.write_bytes(entries)
        (self.src / "Mir9.antt").write_bytes(HEADER + VALUE + RAW)
        self.reject()

    def test_invalid_inventory(self):
        for file, data in ((self.lib, self.lib.read_bytes()[:-1]),
                           (self.manifest, b"core a\n../hidden b core\n"),
                           (self.manifest, b"core a\ncore b\napp c\n"),
                           (self.every, self.every.read_bytes().replace(b"core", b"other")),
                           (self.work / "Mir3", b"record {failures = [bad]; skipped = []}\n")):
            with self.subTest(name=file.name):
                original = file.read_bytes()
                file.write_bytes(data)
                self.reject()
                file.write_bytes(original)
        (self.work / "Mir9").write_bytes(RAW)
        self.reject()

    def test_bad_arguments(self):
        for args in ([], [str(self.work), str(self.manifest), "unexpected"], ["", str(self.manifest)]):
            result = subprocess.run([sys.executable, "-B", "-m", "app.bootstrap_ranges", *args],
                                    capture_output=True, cwd=ROOT, timeout=15)
            self.assertEqual((result.returncode, result.stderr), (2, b""))
            self.assertEqual(json.loads(result.stdout), {"schema": 1, "status": "invalid"})

    def test_linked_input(self):
        saved = self.root / "saved"
        self.every.rename(saved)
        try:
            self.every.symlink_to(saved)
        except (OSError, NotImplementedError):
            self.skipTest("cannot create a local symlink")
        self.reject()

    def test_cli_aggregate_only_and_read_only(self):
        def snapshot():
            return {p: (p.stat().st_mtime_ns, p.read_bytes() if p.is_file() else None)
                    for p in self.root.rglob("*")}

        for code, expected in ((0, REPORT), (2, {"schema": 1, "status": "invalid"})):
            if code:
                (self.src / "StepMir7.antt").unlink()
            before = snapshot()
            result = subprocess.run(
                [sys.executable, "-B", "-m", "app.bootstrap_ranges", self.work, self.manifest],
                cwd=ROOT, capture_output=True, timeout=15,
            )
            self.assertEqual(result.returncode, code)
            self.assertEqual(result.stderr, b"")
            self.assertEqual(json.loads(result.stdout), expected)
            self.assertEqual(snapshot(), before)
