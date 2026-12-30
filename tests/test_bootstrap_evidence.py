"""Exercise the saved bootstrap log and status checks on temporary builds."""

from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from app.bootstrap_evidence import inspect_build


BINARY = b"synthetic fixture"
DIGEST = sha256(BINARY).hexdigest()
START = b"""Stage 0
    Compiling antt
"""
ATTEMPT = b"""Stage 1
syntax: 2 batches
names: private_module
names: app
MIR: 12 batches
"""
FINISH = b"""Stage 2
Stage 3
Stage 4
Stage 5
"""
STAGES = START + ATTEMPT + FINISH
EQUAL = b"Stages 4 and 5 are equal. The compiler is build/rattle, and no theorem covers it.\n"
SUM = DIGEST.encode() + b"  build/rattle\n"
PIECE = b"assembly: PieceGroup%s reached the process memory limit, retrying individual pieces\n"


class EvidenceTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.log = self.root / "driver.log"
        self.build = self.root / "build"
        self.log.write_bytes(STAGES + EQUAL + SUM)
        for stage in ("stage4", "stage5"):
            tree = self.build / stage
            tree.mkdir(parents=True)
            (tree / "rattle").write_bytes(BINARY)
            (tree / "core.interface").write_bytes(b"equal")
        (self.build / "rattle").write_bytes(BINARY)

    def test_complete_and_matching(self):
        self.assertEqual(inspect_build(self.log, self.build, 0), {
            "schema": 1, "status": "equal", "driver_exit": 0, "stage": 5,
            "syntax_batches": 2, "named_crates": 2, "mir_batches": 12,
            "matched_files": 2, "compiler_sha256": DIGEST,
        })

    def test_absent_or_failed_exit_cannot_confirm_existing_files(self):
        for code, status in ((None, "incomplete"), (1, "failed"), (137, "failed")):
            result = inspect_build(self.log, self.build, code)
            self.assertEqual(result["status"], status)
            self.assertIsNone(result["compiler_sha256"])
            self.assertIsNone(result["matched_files"])

    def test_running_and_failed_build_needs_no_tree(self):
        self.log.write_bytes(b"Stage 0\nStage 1\nnames: secret\nMIR: 1")
        for code in (None, 2):
            result = inspect_build(self.log, self.root / "absent", code)
            self.assertEqual(result["stage"], 1)
            self.assertEqual(result["named_crates"], 1)
            self.assertIsNone(result["mir_batches"])

    def test_invalid_success_records(self):
        for log in (
            b"", STAGES, STAGES + SUM, STAGES + EQUAL, STAGES + EQUAL + SUM[:-1],
            STAGES + EQUAL + SUM + b"more\n", STAGES + EQUAL * 2 + SUM,
            STAGES.replace(b"Stage 2\n", b"") + EQUAL + SUM,
            STAGES + STAGES + EQUAL + SUM,
            STAGES + EQUAL + SUM.replace(b"build/rattle", b"build/other"),
        ):
            self.log.write_bytes(log)
            with self.subTest(log=log), self.assertRaises(ValueError):
                inspect_build(self.log, self.build, 0)

    def test_log_controls(self):
        for invalid in (-1, 256, False, "0"):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                inspect_build(self.log, self.build, invalid)
        self.log.write_bytes((STAGES + EQUAL + SUM).replace(b"\n", b"\r\n"))
        self.assertEqual(inspect_build(self.log, self.build, 0)["status"], "equal")
        self.log.write_bytes(b"x" * (1 << 20) + b"\n")
        with self.assertRaises(ValueError):
            inspect_build(self.log, self.build)
        with self.assertRaises(ValueError):
            inspect_build(self.root, self.build)

    def test_marker_order_and_wrong_digest(self):
        for log in (EQUAL + SUM, STAGES + b"Stage 6\n", STAGES + EQUAL + b"0" * 64 + b"  build/rattle\n"):
            self.log.write_bytes(log)
            with self.subTest(log=log), self.assertRaises(ValueError):
                inspect_build(self.log, self.build, 0)

    def test_matching_restarts_require_explicit_count(self):
        for restarts in (1, 2):
            with self.subTest(restarts=restarts):
                attempt = ATTEMPT + b"MIR progress: 1/12 private_module 1s\n"
                data = START + attempt * restarts + ATTEMPT + FINISH + EQUAL + SUM
                self.log.write_bytes(data.replace(b"\n", b"\r\n"))
                with self.assertRaises(ValueError):
                    inspect_build(self.log, self.build, 0)
                result = inspect_build(self.log, self.build, 0, stage1_restarts=restarts)
                self.assertEqual(result, {
                    "schema": 2, "status": "resumed_equal", "driver_exit": 0, "stage": 5,
                    "stage1_restarts": restarts, "syntax_batches": 2, "named_crates": 2,
                    "mir_batches": 12, "matched_files": 2, "compiler_sha256": DIGEST,
                })

    def test_restart_group_fallback_requires_a_current_plan(self):
        fallback = b"MIR: Together65175 reached the process memory limit, retrying individual batches\n"
        trailer = FINISH + EQUAL + SUM
        # Group IDs are item IDs, not batch counts. Different attempts may retry different groups.
        first = START + ATTEMPT + fallback
        self.log.write_bytes(first + ATTEMPT + fallback.replace(b"65175", b"0") + trailer)
        for code, status in ((0, "resumed_equal"), (3, "failed")):
            with self.subTest(code=code):
                result = inspect_build(self.log, self.build, code, stage1_restarts=1)
                self.assertEqual(result["status"], status)
                self.assertEqual(result["mir_batches"], 12)
                self.assertEqual(result["compiler_sha256"], DIGEST if code == 0 else None)

        for attempt in (
            ATTEMPT + fallback.replace(b"\n", b" extra\n"),
            ATTEMPT + fallback.replace(b"65175", b"065175"),
            ATTEMPT + fallback.replace(b"individual", b"grouped"),
            ATTEMPT.replace(b"MIR: 12", fallback + b"MIR: 12"),
            ATTEMPT.replace(b"MIR: 12", b"MIR: 13") + fallback,
        ):
            self.log.write_bytes(first + attempt + trailer)
            with self.subTest(attempt=attempt), self.assertRaises(ValueError):
                inspect_build(self.log, self.build, 0, stage1_restarts=1)

    def test_pair_retries_count_each_refusal_without_changing_the_plan(self):
        parent = b"MIR: Together0 reached the process memory limit, retrying in pairs\n"
        child = b"MIR: TogetherPair0 reached the process memory limit, retrying individual batches\n"
        other = child.replace(b"Pair0", b"Pair65175")
        attempts = START + ATTEMPT + parent + child + other + ATTEMPT + parent
        self.log.write_bytes((attempts + FINISH + EQUAL + SUM).replace(b"\n", b"\r\n"))
        legacy = inspect_build(self.log, self.build, 0, stage1_restarts=1)
        self.assertEqual(legacy["status"], "resumed_equal")
        self.assertEqual(legacy["schema"], 2)
        self.assertEqual(legacy["mir_batches"], 12)
        self.assertNotIn("memory_events", legacy)
        self.assertEqual(inspect_build(self.log, self.build, 0, stage1_restarts=1, memory_events=True), {
            **legacy, "schema": 3, "memory_events": {"imports": 0, "finishes": 0, "mir_groups": 4},
        })

        for bad in (parent.replace(b"Together0", b"TogetherPair0"),
                    child.replace(b"Pair0", b"Pair01"), child.replace(b"Pair0", b"Pair"),
                    parent.replace(b"pairs", b"pairs extra")):
            with self.subTest(bad=bad):
                self.log.write_bytes(START + ATTEMPT + parent + bad + child[:-1])
                report = inspect_build(self.log, self.build, 3, memory_events=True)
                self.assertEqual(report["status"], "failed")
                self.assertEqual(report["memory_events"]["mir_groups"], 1)
                self.log.write_bytes(attempts + bad + FINISH + EQUAL + SUM)
                with self.assertRaises(ValueError):
                    inspect_build(self.log, self.build, 0, stage1_restarts=1)

    def test_restart_count_is_positive_and_exact(self):
        with self.assertRaises(ValueError):
            inspect_build(self.log, self.build, 0, stage1_restarts=1)
        self.log.write_bytes(START + ATTEMPT * 2 + FINISH + EQUAL + SUM)
        for n in (-1, 0, True, "1", 1.0, 2):
            with self.subTest(count=n), self.assertRaises(ValueError):
                inspect_build(self.log, self.build, 0, stage1_restarts=n)
        self.log.write_bytes(START + ATTEMPT * 3)
        for code in (None, 137):
            with self.subTest(code=code), self.assertRaises(ValueError):
                inspect_build(self.log, self.build, code, stage1_restarts=1)

    def test_partial_restart_uses_only_last_attempt(self):
        for partial, syntax, names in (
            (b"Stage 1\n", None, 0),
            (b"Stage 1\nsyntax: 2 batches\nnames: private_module\nnames: ap", 2, 1),
        ):
            self.log.write_bytes(START + ATTEMPT + partial)
            for code, status in ((None, "incomplete"), (255, "failed")):
                with self.subTest(partial=partial, code=code):
                    result = inspect_build(self.log, self.root / "absent", code, stage1_restarts=1)
                    self.assertEqual(result, {
                        "schema": 2, "status": status, "driver_exit": code, "stage": 1,
                        "stage1_restarts": 1, "syntax_batches": syntax, "named_crates": names,
                        "mir_batches": None, "matched_files": None, "compiler_sha256": None,
                    })
            with self.assertRaises(ValueError):
                inspect_build(self.log, self.build, 0, stage1_restarts=1)

    def test_restart_must_match_every_completed_plan(self):
        for changed in (
            ATTEMPT.replace(b"syntax: 2", b"syntax: 3"),
            ATTEMPT.replace(b"MIR: 12", b"MIR: 13"),
            ATTEMPT.replace(b"names: app\n", b""),
            ATTEMPT.replace(b"private_module", b"different_module"),
            ATTEMPT.replace(b"private_module\nnames: app", b"app\nnames: private_module"),
        ):
            # A matching last plan must not hide a different intermediate one.
            self.log.write_bytes(START + ATTEMPT + changed + ATTEMPT + FINISH + EQUAL + SUM)
            for code in (None, 1, 0):
                with self.subTest(changed=changed, code=code), self.assertRaises(ValueError):
                    inspect_build(self.log, self.build, code, stage1_restarts=2)

    def test_restart_requires_ordered_workload_markers(self):
        syntax = b"syntax: 2 batches\n"
        names = b"names: private_module\nnames: app\n"
        mir = b"MIR: 12 batches\n"
        single = b"Stage 1\n" + syntax + b"names: app\n" + mir
        self.log.write_bytes(START + single * 2 + FINISH + EQUAL + SUM)
        self.assertEqual(inspect_build(self.log, self.build, 0, stage1_restarts=1)["named_crates"], 1)
        for plan in (
            names + mir, syntax + mir, syntax + names, names + syntax + mir,
            syntax * 2 + names + mir, syntax + names + mir * 2, syntax + names + mir + names,
            b"syntax: 0 batches\n" + names + mir, syntax + names + b"MIR: 0 batches\n",
            syntax + b"names: \n" + mir, syntax + names + b"MIR: unknown batches\n" + mir,
        ):
            self.log.write_bytes(START + (b"Stage 1\n" + plan) * 2 + FINISH + EQUAL + SUM)
            with self.subTest(plan=plan), self.assertRaises(ValueError):
                inspect_build(self.log, self.build, 0, stage1_restarts=1)

    def test_restart_boundaries_and_trailer(self):
        partial = ATTEMPT.split(b"MIR:")[0]
        resumed = START + ATTEMPT * 2
        for data in (
            START + partial + ATTEMPT + FINISH,
            START + ATTEMPT + partial + FINISH,
            START + ATTEMPT + b"Stage 2\n" + ATTEMPT + FINISH.removeprefix(b"Stage 2\n"),
            resumed + b"Stage 0\n" + FINISH, resumed + b"Stage 2\n" + FINISH,
            resumed + b"Stage 01\n" + FINISH, resumed + FINISH + ATTEMPT,
        ):
            self.log.write_bytes(data + EQUAL + SUM)
            with self.subTest(data=data), self.assertRaises(ValueError):
                inspect_build(self.log, self.build, stage1_restarts=1)
        for trailer in (b"", EQUAL, EQUAL + SUM[:-1], EQUAL + b"0" * 64 + b"  build/rattle\n"):
            self.log.write_bytes(resumed + FINISH + trailer)
            with self.subTest(trailer=trailer), self.assertRaises(ValueError):
                inspect_build(self.log, self.build, 0, stage1_restarts=1)

    def invoke(self, *args):
        result = subprocess.run(
            [sys.executable, "-B", "-m", "app.bootstrap_evidence", self.log, self.build, *args],
            cwd=Path(__file__).resolve().parents[1], capture_output=True, timeout=15,
        )
        for private in (b"private_module", b"different_module", b"core.interface", b"driver.log"):
            self.assertNotIn(private, result.stdout + result.stderr)
        return result

    def test_restart_cli_and_artifact_gates(self):
        resumed = START + ATTEMPT * 2 + FINISH + EQUAL + SUM
        self.log.write_bytes(resumed)
        option = "--stage1-restarts"
        for args, code, status in (
            ((), 2, "incomplete"), (("--exit-code=255",), 1, "failed"),
            (("--exit-code=0",), 0, "resumed_equal"),
        ):
            with self.subTest(args=args):
                result = self.invoke(option, "1", *args)
                self.assertEqual(result.returncode, code)
                record = json.loads(result.stdout)
                self.assertEqual(record["status"], status)
                self.assertEqual(record["stage1_restarts"], 1)
                self.assertEqual(record["compiler_sha256"], DIGEST if code == 0 else None)
                self.assertEqual(record["matched_files"], 2 if code == 0 else None)
        for args in (
            (), (option, "0"), (option, "-1"), (option, "2"), (option,),
            (option, "1", "--exit-code=0"), ("--stage1=1",),
            (option, "1", option + "=1"), (option + "=2", option, "1"),
        ):
            with self.subTest(args=args):
                result = self.invoke("--exit-code=0", *args)
                self.assertEqual(result.returncode, 2)
                self.assertNotIn(b"equal", result.stdout)

        def invalid():
            result = self.invoke(option + "=1", "--exit-code=0")
            self.assertEqual(result.returncode, 2)
            self.assertEqual(json.loads(result.stdout)["status"], "invalid")
            self.assertNotIn(DIGEST.encode(), result.stdout + result.stderr)

        self.log.write_bytes(resumed.replace(b"private_module", b"different_module", 1))
        invalid()
        self.log.write_bytes(resumed)
        artifact = self.build / "stage5/core.interface"
        artifact.write_bytes(b"other")
        invalid()
        artifact.unlink()
        invalid()

    def test_cli_is_read_only_and_omits_private_text(self):
        for args, code, status in (
            ((), 2, "incomplete"), (("--exit-code", "0"), 0, "equal"),
            (("--exit-code", "1"), 1, "failed"),
        ):
            result = self.invoke(*args)
            self.assertEqual(result.returncode, code)
            self.assertEqual(json.loads(result.stdout)["status"], status)
            self.assertNotIn(b"private_module", result.stdout + result.stderr)
        for args in (
            ("--exit-code", "1", "--exit-code=0"),
            ("--exit-code=0", "--exit-code", "1"),
            ("--exit-code=0", "--exit-code=0"),
            ("--exit=0",),
        ):
            with self.subTest(args=args):
                result = self.invoke(*args)
                self.assertEqual(result.returncode, 2)
                self.assertNotIn(b"equal", result.stdout)
        (self.build / "stage5/core.interface").write_bytes(b"other")
        result = self.invoke("--exit-code", "0")
        self.assertEqual(result.returncode, 2)
        self.assertEqual(json.loads(result.stdout)["status"], "invalid")
        self.assertNotIn(b"core.interface", result.stdout + result.stderr)
        self.assertEqual((self.build / "stage5/core.interface").read_bytes(), b"other")

    def test_memory_events_are_opt_in_and_scoped_to_the_current_phase(self):
        empty = inspect_build(self.log, self.build, 0, memory_events=True)
        self.assertEqual(empty["memory_events"], {"imports": 0, "finishes": 0, "mir_groups": 0})
        imported = b"splitting Imported_private_module after reaching the process memory limit\n"
        finished = b"splitting Crate_app after reaching the process memory limit\n"
        retry = b"MIR: Together0 reached the process memory limit, retrying individual batches\n"
        attempt = ATTEMPT.replace(b"names: private_module\n", imported + b"names: private_module\n")
        attempt = attempt.replace(
            b"names: app\n",
            imported + b"note: " + imported + imported.replace(b"\n", b" extra\n")
            + finished + retry + b"names: app\n" + imported + finished,
        )
        data = (START + attempt + finished + retry + retry.replace(b"0", b"01")
                + retry.replace(b"\n", b" extra\n") + FINISH + retry + EQUAL + SUM)
        self.log.write_bytes(data.replace(b"\n", b"\r\n"))
        legacy = inspect_build(self.log, self.build, 0)
        self.assertEqual(legacy["schema"], 1)
        self.assertNotIn("memory_events", legacy)
        result = self.invoke("--memory-events", "--exit-code=0")
        self.assertEqual(result.returncode, 0)
        self.assertNotIn(b"private_module", result.stdout + result.stderr)
        record = json.loads(result.stdout)
        self.assertEqual(record, {
            **empty, "memory_events": {"imports": 1, "finishes": 1, "mir_groups": 1},
        })
        self.assertEqual(record["schema"], 3)
        duplicate = self.invoke("--memory-events", "--memory-events", "--exit-code=0")
        self.assertEqual(duplicate.returncode, 2)
        self.log.write_bytes(b"Stage 4\n")
        invalid = self.invoke("--memory-events")
        self.assertEqual(invalid.returncode, 2)
        self.assertEqual(json.loads(invalid.stdout), {"schema": 3, "status": "invalid"})
        with self.assertRaises(ValueError):
            inspect_build(self.log, self.build, memory_events=1)

    def test_memory_events_span_attempts_without_relaxing_restart_checks(self):
        imported = b"splitting Imported_app after reaching the process memory limit\n"
        finished = b"splitting Crate_app after reaching the process memory limit\n"
        retry = b"MIR: Together65175 reached the process memory limit, retrying individual batches\n"
        first = START + ATTEMPT.replace(b"MIR:", imported + b"MIR:") + retry
        second = ATTEMPT.replace(b"names: private", imported + b"names: private")
        second = second.replace(b"MIR:", finished + b"MIR:") + retry.replace(b"65175", b"0")
        trailer = FINISH + EQUAL + SUM
        self.log.write_bytes(first + second + trailer)
        legacy = inspect_build(self.log, self.build, 0, stage1_restarts=1)
        self.assertEqual(legacy["schema"], 2)
        self.assertNotIn("memory_events", legacy)
        options = dict(stage1_restarts=1, memory_events=True)
        self.assertEqual(inspect_build(self.log, self.build, 0, **options), {
            **legacy, "schema": 3, "memory_events": {"imports": 1, "finishes": 1, "mir_groups": 2},
        })
        with self.assertRaises(ValueError):
            inspect_build(self.log, self.build, 0, memory_events=True)
        for rest in (second + trailer[:-1], second.replace(b"app", b"different_module") + trailer,
                     second.replace(b"MIR: 12", retry + b"MIR: 12") + trailer):
            self.log.write_bytes(first + rest)
            with self.subTest(rest=rest), self.assertRaises(ValueError):
                inspect_build(self.log, self.build, 0, **options)

        self.log.write_bytes(first + second.split(b"MIR: 12")[0] + imported[:-1])
        for code, status in ((None, "incomplete"), (3, "failed")):
            record = inspect_build(self.log, self.root / "absent", code, **options)
            self.assertEqual(record["status"], status)
            self.assertIsNone(record["mir_batches"])
            self.assertIsNone(record["compiler_sha256"])
            self.assertEqual(record["memory_events"], {"imports": 1, "finishes": 1, "mir_groups": 1})

    def test_piece_events_select_schema_four_with_all_memory_counters(self):
        split = b"splitting %s_app after reaching the process memory limit\n"
        attempt = ATTEMPT.replace(b"MIR:", split % b"Imported" + split % b"Crate" + b"MIR:")
        mir = b"MIR: Together0 reached the process memory limit, retrying individual batches\n"
        pieces = b"code: 419 pieces\n" + PIECE % b"0" + PIECE % b"416"
        data = START + attempt + mir + pieces + FINISH + pieces + EQUAL + SUM
        self.log.write_bytes(data.replace(b"\n", b"\r\n"))
        base = inspect_build(self.log, self.build, 0)
        self.assertEqual(base["schema"], 1)
        self.assertNotIn("memory_events", base)
        counts = {"imports": 1, "finishes": 1, "mir_groups": 1}
        self.assertEqual(inspect_build(self.log, self.build, 0, memory_events=True),
                         {**base, "schema": 3, "memory_events": counts})
        expected = {**base, "schema": 4, "memory_events": {**counts, "piece_groups": 2}}
        for both in (False, True):
            self.assertEqual(inspect_build(self.log, self.build, 0, piece_events=True,
                                           memory_events=both), expected)
            args = ["--memory-events"] if both else []
            result = self.invoke("--piece-events", "--exit-code=0", *args)
            self.assertEqual(result.returncode, 0)
            self.assertEqual(json.loads(result.stdout), expected)
        with self.assertRaises(ValueError):
            inspect_build(self.log, self.build, piece_events=1)
        duplicate = self.invoke("--piece-events", "--piece-events", "--exit-code=0")
        self.assertEqual(duplicate.returncode, 2)
        self.assertFalse(duplicate.stdout)

    def test_piece_events_require_a_plan_count_and_exact_in_range_group(self):
        first = PIECE % b"0"
        count = b"code: 8 pieces\n"
        early = ATTEMPT.replace(b"MIR:", count + first + b"MIR:")
        wrong = b"".join(PIECE % n for n in (b"1", b"6", b"8", b"12", b"04", b"-4"))
        wrong += b"note: " + first + first[:-1] + b" extra\n" + first.replace(b"pieces", b"batches")
        for data, total in (
            (early + first, 0),
            (ATTEMPT + count + b"code: bad pieces\n" + first, 0),
            (ATTEMPT + count + b"MIR: 9 batches\n" + first, 0),
            ((ATTEMPT + count + first).replace(b"\n", b"\r\n"), 1),
            (ATTEMPT + count + PIECE % (b"8" * 5000), 0),
            (ATTEMPT.replace(b"12 batches", b"0 batches") + count + first, 0),
            (ATTEMPT + b"code: 08 pieces\ncode: 8 pieces extra\nnote: code: 8 pieces\n" + first, 0),
            (ATTEMPT + b"code: 9223372036854775808 pieces\n" + first, 0),
            (ATTEMPT + b"code: 9223372036854775807 pieces\n" + PIECE % b"9223372036854775804", 1),
            (ATTEMPT + count + wrong + PIECE % b"4" + first + first + first[:-1], 3),
        ):
            with self.subTest(data=data):
                self.log.write_bytes(START + data)
                record = inspect_build(self.log, self.build, 3, piece_events=True)
                self.assertEqual(record["status"], "failed")
                self.assertEqual(record["memory_events"]["piece_groups"], total)

    def test_piece_events_accumulate_across_restarts_but_reset_the_count(self):
        retry = PIECE % b"4"
        first = START + ATTEMPT + b"code: 5 pieces\n" + retry
        second = ATTEMPT + retry + b"code: 1 pieces\n" + retry + PIECE % b"0"
        self.log.write_bytes(first + second + FINISH + EQUAL + SUM)
        base = inspect_build(self.log, self.build, 0, stage1_restarts=1)
        self.assertEqual(base["schema"], 2)
        result = self.invoke("--stage1-restarts=1", "--piece-events", "--exit-code=0")
        self.assertEqual(result.returncode, 0)
        self.assertEqual(json.loads(result.stdout), {
            **base, "schema": 4,
            "memory_events": {"imports": 0, "finishes": 0, "mir_groups": 0, "piece_groups": 2},
        })
        invalid = self.invoke("--piece-events", "--memory-events", "--exit-code=0")
        self.assertEqual(invalid.returncode, 2)
        self.assertEqual(json.loads(invalid.stdout), {"schema": 4, "status": "invalid"})

    def test_driver_signal_cannot_confirm_a_complete_log_or_stale_tree(self):
        failed = inspect_build(self.log, self.build, 137)
        self.assertEqual(failed, {
            "schema": 1, "status": "failed", "driver_exit": 137, "stage": 5,
            "syntax_batches": 2, "named_crates": 2, "mir_batches": 12,
            "matched_files": None, "compiler_sha256": None,
        })
        for number in (1, 15, 64):
            self.assertEqual(inspect_build(self.log, self.build, driver_signal=number), {
                **failed, "schema": 5, "driver_exit": None, "driver_signal": number,
            })
        (self.build / "rattle").write_bytes(b"stale")
        result = self.invoke("--driver-signal", "15")
        self.assertEqual(result.returncode, 1)
        self.assertEqual(json.loads(result.stdout), {
            **failed, "schema": 5, "driver_exit": None, "driver_signal": 15,
        })

    def test_driver_signal_requires_one_valid_outcome(self):
        with self.assertRaises(ValueError):
            inspect_build(self.log, self.build, -15)
        for number in (False, True, -15, 0, 65, 15.0, "15"):
            with self.subTest(number=number), self.assertRaises(ValueError):
                inspect_build(self.log, self.build, driver_signal=number)
        for code in (0, 137):
            with self.subTest(code=code), self.assertRaises(ValueError):
                inspect_build(self.log, self.build, code, driver_signal=15)
        for args in (
            ("--driver-signal=15", "--driver-signal", "15"),
            ("--driver-signal=15", "--exit-code=0"),
            ("--exit-code=137", "--driver-signal=9"),
        ):
            with self.subTest(args=args):
                result = self.invoke(*args)
                self.assertEqual(result.returncode, 2)
                self.assertFalse(result.stdout)
        for option in ("--driver-signal=0", "--driver-signal=65", "--exit-code=-15"):
            self.assertEqual(self.invoke(option).returncode, 2)

    def test_driver_signal_preserves_partial_progress_and_strict_restarts(self):
        first = START + ATTEMPT + b"code: 5 pieces\n" + PIECE % b"4"
        second = ATTEMPT + b"code: 5 pieces\n" + (PIECE % b"0")[:-1]
        self.log.write_bytes(first + second)
        options = dict(driver_signal=9, stage1_restarts=1, piece_events=True)
        args = ("--driver-signal=9", "--stage1-restarts=1", "--piece-events")
        expected = {
            "schema": 5, "status": "failed", "driver_exit": None, "driver_signal": 9,
            "stage": 1, "stage1_restarts": 1, "syntax_batches": 2, "named_crates": 2,
            "mir_batches": 12, "matched_files": None, "compiler_sha256": None,
            "memory_events": {"imports": 0, "finishes": 0, "mir_groups": 0, "piece_groups": 1},
        }
        self.assertEqual(inspect_build(self.log, self.root / "absent", **options), expected)
        result = self.invoke(*args)
        self.assertEqual(result.returncode, 1)
        self.assertEqual(json.loads(result.stdout), expected)
        for data in (first, first + second.replace(b"private_module", b"different_module")):
            self.log.write_bytes(data)
            with self.subTest(data=data), self.assertRaises(ValueError):
                inspect_build(self.log, self.build, **options)
            result = self.invoke(*args)
            self.assertEqual(result.returncode, 2)
            self.assertEqual(json.loads(result.stdout), {"schema": 5, "status": "invalid"})
