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
PAIR_REPORT = {**REPORT, "schema": 3, "group_width": 4, "groups": 4,
               "pair_groups": 0, "ranges": 13, "end": 38}
# The process monitor rounds to whole MiB, so the reported numbers may be equal.
REFUSAL = (b"antt: out of room: this process holds 4096 MiB of memory, over its limit of "
           b"4096 MiB (--process-memory SIZE; by default ...)\n")
RAW = b"record {failures = []; skipped = []; definitions = []}\n"
VALUE = b"abbrev pub value : Translated\nvalue = "


def named(count):
    return b"record {failures = []; count = %d; own = empty; indexes = no_items}\n" % count


def together(crate, *cuts):
    seen = f"Seen_{crate}"
    terms = "".join(f"translate_batch {seen} {a} {b} ∷ " for a, b in zip(cuts, cuts[1:]))
    return HEADER + (f"from Build.{seen} use value as {seen}\n"
                     f"abbrev pub value : List Translated\nvalue = {terms}[]\n").encode()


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
        (self.work / "Crate_core").write_bytes(named(0))
        (self.work / "Crate_app").write_bytes(named(7))
        self.every = self.src / "Every.antt"
        self.every.write_bytes(HEADER + b"from Build.Crate_core use value as Crate_core\n"
                               b"from Build.Crate_app use value as Crate_app\n")
        self.lib = self.src / "Lib.antt"
        self.leaves([0, 3, 7, 9])

    def leaves(self, cuts):
        (self.work / "Ends").write_bytes(("(" + " ∷ ".join(map(str, cuts)) + " ∷ [])\n").encode())
        entries = [b"pub mod StepTogether0\n"]
        for start, end in zip(cuts, cuts[1:]):
            crate = "core" if start < 7 else "app"
            seen = f"Seen_{crate}"
            name = f"Mir{start}"
            dep = f"from Build.{seen} use value as {seen}\n".encode()
            term = f"translate_batch {seen} {start} {end}\n".encode()
            (self.src / f"Step{name}.antt").write_bytes(HEADER + dep + VALUE + term)
            (self.work / name).write_bytes(RAW)
            (self.src / f"{name}.antt").write_bytes(HEADER + VALUE + RAW)
            entries.append(f"pub mod Step{name}\npub mod {name}\n".encode())
        self.lib.write_bytes(b"".join(reversed(entries)))

    def reject(self, width=None, **options):
        with self.assertRaises((ValueError, OSError)):
            inspect_ranges(self.work, self.manifest, group_width=width, **options)

    def test_groups_restart_at_each_crate_and_omit_singletons(self):
        self.leaves([0, 3, 7, 9, 12, 15, 16, 19, 22, 28])
        (self.src / "StepTogether0.antt").write_bytes(together("core", 0, 3, 7))
        entries = self.lib.read_bytes() + b"pub mod StepTogether7\npub mod StepTogether16\n"
        for width, groups in (
            (4, [(7, 9, 12, 15, 16), (16, 19, 22, 28)]),
            (2, [(7, 9, 12), (12, 15, 16), (16, 19, 22)]),
        ):
            with self.subTest(width=width):
                for cuts in groups:
                    (self.src / f"StepTogether{cuts[0]}.antt").write_bytes(together("app", *cuts))
                self.lib.write_bytes(entries + (b"pub mod StepTogether12\n" if width == 2 else b""))
                self.assertEqual(inspect_ranges(self.work, self.manifest, group_width=width), {
                    **REPORT, "schema": 2, "ranges": 9, "end": 28, "group_width": width,
                    "groups": len(groups) + 1,
                })
                self.reject(2 if width == 4 else 4)

    def test_only_requested_groups_need_exact_sources_and_registrations(self):
        self.assertEqual(inspect_ranges(self.work, self.manifest), REPORT)
        for width in (1, 2, 4):
            self.reject(width)
        entries = self.lib.read_bytes()
        line = b"pub mod StepTogether0\n"
        self.lib.write_bytes(entries.replace(line, b""))
        self.assertEqual(inspect_ranges(self.work, self.manifest, group_width=1),
                         {**REPORT, "schema": 2, "group_width": 1, "groups": 0})
        for width in (True, False, 0, 3, "1", 1.0):
            self.reject(width)
        step = self.src / "StepTogether0.antt"
        valid = together("core", 0, 3, 7)
        step.write_bytes(valid)
        for index in (entries.replace(line, b""), entries + line, entries + b"pub mod StepTogether7\n"):
            self.lib.write_bytes(index)
            self.reject(4)
        self.lib.write_bytes(entries)
        self.reject(1)
        for data in (valid[:-1], valid.replace(b"Build.Seen_core", b"Build.Seen_app"),
                     together("core", 0, 3, 7, 9), together("core", 0, 3), together("core", 1, 3, 7),
                     valid.replace(b"3 7", b"0 3").replace(b"0 3", b"3 7", 1)):
            step.write_bytes(data)
            self.reject(4)
        step.write_bytes(valid)
        (self.src / "StepTogether7.antt").write_bytes(together("app", 7, 9))
        self.reject(4)

    def pair_plan(self, *refused):
        # Two full groups, a short core group and a three-way tail in app.
        self.leaves([0, 3, 7, 9, 12, 15, 16, 19, 22, 28, 30, 33, 35, 38])
        (self.src / "StepTogether0.antt").write_bytes(together("core", 0, 3, 7))
        entries = self.lib.read_bytes()

        def register(prefix, cuts):
            name = f"StepTogether{prefix}{cuts[0]}"
            (self.src / f"{name}.antt").write_bytes(together("app", *cuts))
            return f"pub mod {name}\n".encode()

        for cuts in ((7, 9, 12, 15, 16), (16, 19, 22, 28, 30), (30, 33, 35, 38)):
            entries += register("", cuts)
            first = cuts[0]
            if first in refused:
                entries += register("Pair", cuts[:3]) + register("Pair", cuts[2:])
            if len(cuts) == 5:
                log = b"earlier note\n" + REFUSAL + b"later note\n" if first in refused else b""
                (self.work / f"Together{first}.log").write_bytes(log)
        self.lib.write_bytes(entries)

    def test_retry_pairs_only_from_four_way_process_refusals(self):
        self.pair_plan()
        (self.work / "Together30.log").write_bytes(REFUSAL)
        log = self.work / "Together7.log"
        for message in (b"", b"note: " + REFUSAL, REFUSAL.replace(b"4096", b"4.0"),
                        REFUSAL.replace(b"SIZE;", b"SIZE:"), REFUSAL.replace(b"--process-", b"--")):
            with self.subTest(message=message):
                log.write_bytes(message)
                self.assertEqual(inspect_ranges(self.work, self.manifest, group_width=4,
                                                retry_pairs=True), PAIR_REPORT)
        log.write_bytes(REFUSAL)
        self.reject(4, retry_pairs=True)
        log.write_bytes(b"")
        for first in (7, 16):
            path = self.work / f"Together{first}.log"
            path.unlink()
            self.reject(4, retry_pairs=True)
            path.write_bytes(b"")

    def test_retry_pairs_check_both_children_and_parent_inventory(self):
        self.pair_plan(7, 16)
        self.assertEqual(inspect_ranges(self.work, self.manifest, group_width=4, retry_pairs=True),
                         {**PAIR_REPORT, "pair_groups": 4})
        self.reject(4)
        entries = self.lib.read_bytes()
        for start in (7, 12, 16, 22):
            with self.subTest(start=start):
                step = self.src / f"StepTogetherPair{start}.antt"
                data = step.read_bytes()
                step.unlink()
                self.reject(4, retry_pairs=True)
                step.write_bytes(data)
                line = f"pub mod StepTogetherPair{start}\n".encode()
                for index in (entries.replace(line, b""), entries + line):
                    self.lib.write_bytes(index)
                    self.reject(4, retry_pairs=True)
                self.lib.write_bytes(entries)
        step = self.src / "StepTogetherPair7.antt"
        data = step.read_bytes()
        for wrong in (together("core", 7, 9, 12), together("app", 12, 15, 16),
                      together("app", 7, 9), data + b"\n",
                      data.replace(b"9 12", b"7 9").replace(b"7 9", b"9 12", 1)):
            with self.subTest(tail=wrong[-110:]):
                step.write_bytes(wrong)
                self.reject(4, retry_pairs=True)
        step.write_bytes(data)
        # Both children are well formed, but their parent no longer calls for a retry.
        (self.work / "Together16.log").write_bytes(b"")
        self.reject(4, retry_pairs=True)

    def test_retry_pairs_require_width_four(self):
        (self.src / "StepTogether0.antt").write_bytes(together("core", 0, 3, 7))
        for width in (None, 2):
            self.reject(width, retry_pairs=True)
        self.lib.write_bytes(self.lib.read_bytes().replace(b"pub mod StepTogether0\n", b""))
        (self.src / "StepTogether0.antt").unlink()
        self.reject(1, retry_pairs=True)

    def test_retry_pairs_cli(self):
        self.pair_plan(16)
        width = ["--group-width", "4"]
        retry = ["--retry-pairs"]
        invalid = {"schema": 3, "status": "invalid"}
        for args, code, expected in (
            (width + retry, 0, {**PAIR_REPORT, "pair_groups": 2}),
            (retry, 2, invalid), (["--group-width", "2"] + retry, 2, invalid),
            (width + retry * 2, 2, invalid), (retry + width, 2, invalid),
            (width, 2, {"schema": 2, "status": "invalid"}),
        ):
            with self.subTest(args=args):
                result = subprocess.run(
                    [sys.executable, "-B", "-m", "app.bootstrap_ranges", self.work, self.manifest, *args],
                    cwd=ROOT, capture_output=True, timeout=15,
                )
                self.assertEqual((result.returncode, result.stderr), (code, b""))
                self.assertEqual(json.loads(result.stdout), expected)

    def write_core_join(self):
        (self.src / "Crate_core.antt").write_bytes(
            HEADER + b"from RattleStage0.Split use left_table, right_table, join_table\n"
            b"from Build.LeftCrate_core use value as LeftCrate_core\n"
            b"from Build.RightCrate_core use value as RightCrate_core\n"
            b"abbrev pub value : Named\nvalue = join_table LeftCrate_core RightCrate_core\n")

    def test_whole_and_split_with_overwritten_dispatch(self):
        self.assertEqual(inspect_ranges(self.work, self.manifest), REPORT)
        (self.work / "calls").write_bytes(b"later assembly job\n")
        (self.work / "Ends").write_bytes("3 ∷ 7 ∷ 9 ∷ []\n".encode())
        (self.work / "Crate_core").rename(self.work / "LeftCrate_core")
        right = self.work / "RightCrate_core"
        self.reject()
        right.write_bytes(named(0))
        self.reject()
        self.write_core_join()
        self.assertEqual(inspect_ranges(self.work, self.manifest), REPORT)
        right.write_bytes(named(3))
        self.reject()
        right.write_bytes(named(0))
        (self.work / "Crate_core").write_bytes(named(0))
        self.reject()

    def quarters(self, crate, count):
        (self.work / f"Crate_{crate}").unlink()
        names = [f"{side}Crate_{crate}" for side in ("Header", "First", "Second", "Third", "Fourth")]
        for name in names:
            (self.work / name).write_bytes(named(count))
        join = ("from RattleStage0.Split use named_header, first_part, second_part, "
                "third_part, fourth_part, join_parts\n")
        join += "".join(f"from Build.{name} use value as {name}\n" for name in names)
        join += "abbrev pub value : Named\nvalue = join_parts " + " ".join(names) + "\n"
        (self.src / f"Crate_{crate}.antt").write_bytes(HEADER + join.encode())
        return [self.work / name for name in names]

    def test_quartered_finishes_require_all_counts_and_exact_join(self):
        parts = self.quarters("app", 7)
        self.assertEqual(inspect_ranges(self.work, self.manifest), REPORT)
        for path in parts:
            with self.subTest(part=path.name):
                path.unlink()
                self.reject()
                for data in (named(3), named(7).replace(b"7;", b"07;"), named(7).replace(b"[]", b"[bad]")):
                    path.write_bytes(data)
                    self.reject()
                path.write_bytes(named(7))
        module = self.src / "Crate_app.antt"
        valid = module.read_bytes()
        for data in (valid[:-1], valid.replace(b"join_parts", b"join_table"),
                     valid.replace(b"Build.FirstCrate", b"Build.SecondCrate"),
                     valid.replace(b"ThirdCrate_app FourthCrate_app", b"FourthCrate_app ThirdCrate_app")):
            with self.subTest(data=data[-128:]):
                module.write_bytes(data)
                self.reject()
        module.write_bytes(valid)
        self.quarters("core", 0)
        self.pair_plan(7)
        self.assertEqual(inspect_ranges(self.work, self.manifest, group_width=4, retry_pairs=True),
                         {**PAIR_REPORT, "pair_groups": 2})

    def test_mixed_finish_layouts(self):
        (self.work / "HeaderCrate_core").write_bytes(named(0))
        self.reject()
        (self.work / "HeaderCrate_core").unlink()
        self.quarters("app", 7)
        for name in ("Crate_app", "LeftCrate_app", "RightCrate_app"):
            with self.subTest(extra=name):
                (self.work / name).write_bytes(named(7))
                self.reject()
                (self.work / name).unlink()
        (self.work / "Crate_core").rename(self.work / "LeftCrate_core")
        (self.work / "RightCrate_core").write_bytes(named(0))
        self.write_core_join()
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

        option = ["--group-width", "4"]
        invalid = {"schema": 2, "status": "invalid"}
        (self.src / "StepTogether0.antt").write_bytes(together("core", 0, 3, 7))
        for args, code, expected in (
            ([], 0, REPORT),
            (option, 0, {**REPORT, "schema": 2, "group_width": 4, "groups": 1}),
            (["--group-width", "3"], 2, invalid), (option * 2, 2, invalid),
            (["--group-width"], 2, invalid),
            ([], 2, {"schema": 1, "status": "invalid"}), (option, 2, invalid),
        ):
            if not args and code:
                (self.src / "StepMir7.antt").unlink()
            before = snapshot()
            result = subprocess.run(
                [sys.executable, "-B", "-m", "app.bootstrap_ranges", self.work, self.manifest, *args],
                cwd=ROOT, capture_output=True, timeout=15,
            )
            self.assertEqual(result.returncode, code)
            self.assertEqual(result.stderr, b"")
            self.assertEqual(json.loads(result.stdout), expected)
            self.assertEqual(snapshot(), before)
