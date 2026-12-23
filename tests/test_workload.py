"""Host controls for the fixed AnTT workload. No simulated run proves a term."""
import contextlib
import hashlib
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from app import check_workload as workload


def table(micros="10", steps="5"):
    lines = ["\t".join(workload.COLUMNS)]
    for n in range(234):
        lines.append(f"item{n}\tdef\t{micros}\t{steps}\t0\t0\t\t\t600\t")
    return ("\n".join(lines) + "\n").encode()


class WorkloadTests(unittest.TestCase):
    def test_only_elapsed_time_is_removed(self):
        digest, steps = workload.fingerprint(table())
        self.assertEqual(steps, 1170)
        self.assertEqual(workload.fingerprint(table("12"))[0], digest)
        for before, after in [(b"item0", b"renamed"), (b"\t5\t", b"\t6\t"),
                              (b"\t600\t", b"\t601\t"), (b"\t\t\t", b"\tread\t\t")]:
            self.assertNotEqual(workload.fingerprint(table().replace(before, after, 1))[0], digest)
        rows = table().splitlines(keepends=True)
        rows[2], rows[1] = rows[1], rows[2]
        self.assertNotEqual(workload.fingerprint(b"".join(rows))[0], digest)

    def test_invalid_table(self):
        for data in [b"", b"\xff", table("NaN"), table(steps="-1"),
                     table().replace(b"micros", b"steps"),
                     table().replace(b"item1\t", b"item0\t"),
                     table().replace(b"600\t", b"600", 1),
                     table().rsplit(b"\n", 2)[0]]:
            with self.subTest(data=data[:25]), self.assertRaises(ValueError):
                workload.fingerprint(data)

    def test_public_inputs_and_no_workspace_output(self):
        original = workload.WORKLOAD / "All.core.antt"
        before = original.read_bytes() if original.exists() else None
        with tempfile.TemporaryDirectory() as tmp:
            path = workload.assemble(Path(tmp))
            self.assertEqual(path.parent, Path(tmp))
            self.assertEqual(workload.digest(path), workload.INPUT)
        self.assertEqual(original.read_bytes() if original.exists() else None, before)

    def test_changed_workload_stops_before_checker(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "All.core.antt"
            source.write_bytes(b"modified")
            binary = root / "tool"
            binary.write_bytes(b"regular file")
            with patch.object(workload, "assemble", return_value=source), \
                    patch.object(subprocess, "run") as run:
                with self.assertRaisesRegex(ValueError, "^workload changed$"):
                    workload.compare(root, [("candidate", binary)])
                run.assert_not_called()

    def invoke(self, reply, baseline=False):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            exe = folder / "tool"
            exe.write_bytes(b"trusted test double")
            args = ["--antt", str(exe)]
            if baseline:
                other = folder / "other"
                other.write_bytes(b"other test double")
                args += ["--baseline", str(other)]
            output = io.StringIO()

            def assemble(root):
                target = root / "All.core.antt"
                target.write_bytes(b"demo")
                return target

            with patch.object(workload, "assemble", side_effect=assemble), \
                    patch.object(workload, "INPUT", hashlib.sha256(b"demo").hexdigest()), \
                    patch.object(workload, "EXPECTED", workload.fingerprint(table())[0]), \
                    patch.object(subprocess, "run", side_effect=reply) as run, \
                    contextlib.redirect_stdout(output):
                code = workload.main(args)
            self.assertNotIn(str(folder), output.getvalue())
            self.assertNotIn("private", output.getvalue())
            return code, json.loads(output.getvalue()), run.call_args_list

    def test_four_runs_use_isolated_caches(self):
        result = subprocess.CompletedProcess([], 0, table(), b"peak RSS 22 MB\n")
        code, data, calls = self.invoke([result] * 4, True)
        self.assertEqual((code, data["status"]), (0, "match"))
        self.assertEqual([r["jobs"] for r in data["runs"]], [1, 4, 1, 4])
        self.assertEqual(len({c.kwargs["env"]["ANTT_CACHE_DIR"] for c in calls}), 4)
        self.assertTrue(all(c.kwargs["timeout"] > 0 for c in calls))
        self.assertEqual(len({r["binary_sha256"] for r in data["runs"]}), 2)
        self.assertFalse(Path(calls[0].kwargs["cwd"]).exists())

    def test_drift_even_if_both_threads_agree(self):
        wrong = subprocess.CompletedProcess([], 0, table(steps="6"), b"")
        code, data, _ = self.invoke([wrong, wrong])
        self.assertEqual((code, data["status"]), (1, "drift"))

    def test_incomplete_run_never_matches(self):
        good = subprocess.CompletedProcess([], 0, table(), b"")
        for bad in [subprocess.CompletedProcess([], 0, b"private", b""),
                    subprocess.CalledProcessError(1, "private"),
                    subprocess.TimeoutExpired("private", 1), OSError("private")]:
            code, data, _ = self.invoke([good, bad])
            self.assertEqual((code, data["status"]), (2, "error"))

    def test_non_file_rejected_before_reading(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(workload, "digest") as digest, \
                patch.object(workload, "assemble") as assemble, contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(workload.main(["--antt", tmp]), 2)
            candidate = Path(tmp) / "candidate"
            candidate.touch()
            self.assertEqual(workload.main(["--antt", str(candidate), "--baseline", tmp]), 2)
            digest.assert_not_called()
            assemble.assert_not_called()

    def test_missing_checker_cli(self):
        with tempfile.TemporaryDirectory() as tmp:
            result = subprocess.run(
                [sys.executable, "-B", "-m", "app.check_workload",
                 "--antt", str(Path(tmp) / "private")],
                cwd=workload.ROOT, capture_output=True, timeout=30,
            )
            self.assertEqual(result.returncode, 2)
            self.assertEqual(json.loads(result.stdout)["status"], "error")
            self.assertEqual(result.stderr, b"")
            self.assertNotIn(b"private", result.stdout)
