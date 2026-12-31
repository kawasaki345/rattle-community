"""Verify the saved survey partition independently of request coverage."""

import json
from pathlib import Path
from string import ascii_lowercase
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from app.bootstrap_survey import check_survey


LIMIT = (1 << 63) - 1


class SurveyPlanTests(unittest.TestCase):
    def fixture(self, *rounds):
        """Place each next round's requests in the preceding round's last response."""
        tmp = TemporaryDirectory(prefix="private survey ")
        self.addCleanup(tmp.cleanup)
        work = Path(tmp.name)
        (work / "new").touch()
        (work / "SurveyRuntime.lines").touch()
        response = work / "SurveyMain.lines"
        seen = []
        for number, sizes in enumerate(rounds, 1000):
            rows = [f"private_{number}_{i:03}\n".encode() for i in range(sum(sizes))]
            # Duplicate and previously visited requests do not widen a batch.
            needs = rows + rows[:1] + seen[:1]
            response.write_bytes(b"".join(b"needs " + row for row in needs))
            seen.extend(rows)
            start = 0
            for index, size in enumerate(sizes):
                name = f"_{number}_a{ascii_lowercase[index]}"
                (work / name).write_bytes(b"".join(rows[start:start + size]))
                start += size
                response = work / f"Survey{name}.lines"
                response.touch()
        response.write_bytes(b"code 1 2 3 0 data\n")
        (work / "seen").write_bytes(b"".join(seen))
        return work

    def test_each_round_uses_its_own_cap_ceiling_or_floor(self):
        layout = ((45, 45, 31), (42, 41), (40, 1))
        work = self.fixture(*layout)
        base = check_survey(work)
        self.assertEqual(base["schema"], 1)
        self.assertEqual(check_survey(work, jobs=None, batch_limit=None), base)
        self.assertEqual(check_survey(work, jobs=2, batch_limit=45), {
            **base, "schema": 2, "jobs": 2, "batch_limit": 45, "max_batch": 45,
        })
        # Identical ordered rows, batch count and overall maximum can hide a bad split.
        for i, replacement in enumerate(((45, 31, 45), (41, 42), (39, 2))):
            with self.subTest(round=1000 + i):
                changed = self.fixture(*layout[:i], replacement, *layout[i + 1:])
                self.assertEqual(check_survey(changed), base)
                with self.assertRaises(ValueError):
                    check_survey(changed, jobs=2, batch_limit=45)

    def test_maximum_is_observed_and_digest_is_partition_independent(self):
        empty = check_survey(self.fixture(), jobs=9999, batch_limit=LIMIT)
        self.assertEqual(empty["max_batch"], 0)
        tiny = check_survey(self.fixture((3,)), jobs=1, batch_limit=40)
        self.assertEqual(tiny["max_batch"], 3)
        capped = check_survey(self.fixture((40, 40)), jobs=1, batch_limit=40)
        whole = check_survey(self.fixture((80,)), jobs=1, batch_limit=LIMIT)
        self.assertEqual((capped["max_batch"], whole["max_batch"]), (40, 80))
        self.assertEqual(capped["sha256"], whole["sha256"])

    def test_both_options_must_be_in_range_and_exact_integers(self):
        work = self.fixture()
        for jobs, limit in (
            (None, 40), (1, None), (True, 40), (1.0, 40), ("1", 40), (0, 40),
            (10000, 40), (1, 39), (1, LIMIT + 1), (1, 40.0), (1, "40"), (1, True),
        ):
            with self.subTest(jobs=jobs, limit=limit), self.assertRaises(ValueError):
                check_survey(work, jobs=jobs, batch_limit=limit)

    def test_cli_rejects_wrong_plans_and_noncanonical_arguments_privately(self):
        work = self.fixture((41, 40))

        def invoke(*args, status):
            result = subprocess.run(
                [sys.executable, "-B", "-m", "app.bootstrap_survey", work, *args],
                cwd=Path(__file__).resolve().parents[1], capture_output=True, timeout=15,
            )
            self.assertEqual((result.returncode, result.stderr), (status, b""))
            self.assertNotIn(b"private", result.stdout)
            return json.loads(result.stdout)

        valid = ("--jobs", "2", "--batch-limit", "45")
        self.assertEqual(invoke(*valid, status=0), check_survey(work, jobs=2, batch_limit=45))
        for args in (
            valid[:2], valid[2:], valid[2:] + valid[:2], valid + valid[:2],
            ("--jobs", "1", "--batch-limit", "45"), ("--jobs", "02", "--batch-limit", "45"),
            (*valid[:3], "+45"), (*valid[:3], "４５"), (*valid[:3], "45 "),
            (*valid[:3], "private_limit"), (*valid[:3], str(LIMIT + 1)),
        ):
            with self.subTest(args=args):
                self.assertEqual(invoke(*args, status=2), {"schema": 2, "status": "invalid"})
        self.assertEqual(invoke("--unknown", status=2), {"schema": 1, "status": "invalid"})
