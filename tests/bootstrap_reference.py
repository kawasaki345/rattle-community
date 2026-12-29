"""Exercise the Linux reference harness with a substitute builder and checker."""

import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest


HARNESS = Path(__file__).resolve().parents[1] / "rattle/reference/tests/run.sh"
STAGE = r"""#!/bin/bash
set -eu
[[ $* == "--unproved crates program" ]]
if [[ $MODE == blocked || $MODE == blank ]]; then echo stage >> "$TRACE"; fi
mkdir -p "$WORK/src"
if [[ $MODE == limits || $MODE == check_failure ]]; then
  "$ANTT" check --step-limit 400000000000 "src/My Proof.antt"
  bash -eu -c '"$ANTT" nf --whole --process-memory 1GiB src/Small.antt value'
  bash -eu -c 'env "$ANTT" nf --whole --process-memory 4GiB src/Large.antt value'
fi
case $MODE in
  stage) echo 'partial build' > "$WORK/progress"; exit 19 ;;
  missing) ;;
  unreadable) mkdir "$WORK/skipped" ;;  # Even root cannot read a directory as text.
  skipped) echo 'skipped 7 cases::case0::needed: refused' > "$WORK/skipped" ;;
  unused)
    printf '%s\n' 'skipped 1 core::other: refused' 'skipped 7 cases::case0::unused: refused' > "$WORK/skipped" ;;
  *) : > "$WORK/skipped" ;;
esac
if [[ $MODE == absent ]]; then exit 0; fi
cat > program <<'SH'
#!/bin/bash
echo 'program output'
case $MODE in
  alarm) kill -ALRM "$$" ;;
  timeout|closed)
    trap '' TERM
    echo "$$" > "$RUNNER_PID"
    if [[ $MODE == closed ]]; then exec >/dev/null 2>&1; fi
    sleep 6
    echo late >> "$TRACE"
    exit 124 ;;
  high)
    [[ $("$REAL_OD" -An -v -tx1 | tr -d '[:space:]') == 00 ]] || exit 1
    exit "$RETURN_BYTE" ;;
  wrong_status) exit 3 ;;
esac
exit 7
SH
if [[ $MODE != noexec ]]; then chmod +x program; fi
"""

CHECKER = r"""#!/usr/bin/env python3
import json
import os
from pathlib import Path
import sys

mode = os.environ["MODE"]
args = sys.argv[1:]
if args[0] == "check" or args[1] == "--whole":
    with open(os.environ["TRACE"], "a") as log:
        print(json.dumps(args), file=log)
    sys.exit(17 if mode == "check_failure" else 0)
cap = os.environ.get("EXPECT_MIB")
suffix = ["--process-memory", cap + "MiB", "-j", "1"] if cap else []
assert args[:5] == ["nf", "--step-limit", "10000000000", "--memory-limit", "256GiB"]
assert args[6:] == ["value", *suffix]
# Identify the case from the source bytes emitted by the harness.
data = Path(args[5]).read_text().split("value = verdict [ ")[1]
source = bytes(int(n) for n in data.split("]")[0].split(",") if n.strip())
case = source.splitlines()[0].decode().removeprefix("// ")
answers = {"serial": "valid", "worker": "invalid: wrong type", "other": "valid"}
answer = "valid" if mode == "wrong_verdict" and case == "worker" else answers[case]
print(f'"{answer}"', flush=True)
with open(os.environ["TRACE"], "a") as log:
    print(case, file=log)
if mode == "silent":
    sys.exit(3)
if mode == "diagnostic" or (mode == "parallel" and case != "serial"):
    # The final line has no newline.
    sys.stderr.write(f"{case} failed\n  detail for {case}")
    sys.exit(17 if case == "other" else 3)
if mode == "noisy":
    print(f"checked {case}", file=sys.stderr)
if mode == case:
    sys.exit(17)
"""

OD = r"""#!/bin/bash
set -eu
"$REAL_OD" "$@"
if [[ $MODE = od && ${!#} = */b.rt ]]; then
  echo od >> "$TRACE"
  exit 17
fi
"""


class BootstrapReference(unittest.TestCase):
    def run_harness(self, mode, *, work=None, relative=False, expected=7, mib=None):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            tests = root / "reference/tests"
            tests.mkdir(parents=True)
            shutil.copyfile(HARNESS, tests / "run.sh")
            (tests / "Verdict.antt.in").touch()
            output = "" if mode in ("launch", "absent", "noexec") else "//= program output\n"
            for path, content in (
                (root / "reference/stage0/stage0.sh", STAGE),
                (root / "chosen checker", CHECKER),
                (root / "od", OD),
                (tests / "programs/example/return.rt", output + f"//= returns {expected}\n"),
                (tests / "verdicts/example/a.rt", "// serial\n//= valid\n"),
                (tests / "verdicts/example/b.rt", "// worker\n//= invalid: wrong type\n"),
                (tests / "verdicts/example/c.rt", "// other\n//= valid\n"),
            ):
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(content)
                if path.suffix != ".rt":
                    path.chmod(0o755)
            trace = root / "calls"
            trace.touch()
            scratch = root / "scratch"
            scratch.mkdir()
            env = {"PATH": f"{root}:{os.environ['PATH']}", "TMPDIR": scratch.name if relative else str(scratch),
                   "RUN_UNDER": "env", "JOBS": "2",
                   "ANTT": str(root / "chosen checker"), "TRACE": str(trace), "MODE": mode, "REAL_OD": shutil.which("od")}
            if mib is not None:
                (root / "bootstrap").mkdir()
                worker = root / "bootstrap/antt-worker.sh"
                shutil.copyfile(HARNESS.parents[2] / "bootstrap/antt-worker.sh", worker)
                worker.chmod(0o755)
                env.update(RATTLE_REFERENCE_ANTT_MIB=mib, EXPECT_MIB=mib)
            if mode == "launch":
                env["RUN_UNDER"] = str(root / "absent-runner")
            elif mode == "blank":
                env["RUN_UNDER"] = " \t "
            elif mode in ("timeout", "closed"):
                # Shorten only the test copy. The runner ignores TERM and would
                # otherwise outlive its observer or hold the comparison open.
                script = tests / "run.sh"
                source = script.read_text()
                self.assertEqual(source.count("runner.wait(timeout=60)"), 1)
                script.write_text(source.replace("runner.wait(timeout=60)", "runner.wait(timeout=0.5)"))
                env["RUNNER_PID"] = str(root / "pid")
            elif mode == "high":
                env["RUN_UNDER"] = f"env RETURN_BYTE={expected}"
            if work is not None:
                env["RATTLE_REFERENCE_WORK"] = os.path.relpath(work, root) if relative else str(work)
            result = subprocess.run(["bash", tests / "run.sh"], cwd=root, env=env,
                                    capture_output=True, text=True, timeout=15)
            if mode in ("timeout", "closed"):
                pid = int((root / "pid").read_text())
                self.assertFalse(Path(f"/proc/{pid}").exists())
                self.assertIn("program timed out", result.stderr)
            self.assertEqual(list(scratch.iterdir()), [])
            return result, trace.read_text().splitlines()

    def test_checker_limits_in_stage_and_verdict_workers(self):
        for cap, small, large in ((None, "1GiB", "4GiB"), ("2304", "1GiB", "2304MiB"),
                                  ("1", "1MiB", "1MiB"), ("999999", "1GiB", "4GiB")):
            with self.subTest(cap=cap):
                result, calls = self.run_harness("limits", mib=cap)
                self.assertEqual(result.returncode, 0, result.stderr)
                jobs = ["-j", "1"] if cap else []
                limit = ["--process-memory", cap + "MiB"] if cap else []
                self.assertEqual([json.loads(line) for line in calls[:3]], [
                    ["check", "--step-limit", "400000000000", "src/My Proof.antt", *limit, *jobs],
                    ["nf", "--whole", "--process-memory", small, "src/Small.antt", "value", *jobs],
                    ["nf", "--whole", "--process-memory", large, "src/Large.antt", "value", *jobs],
                ])
                self.assertEqual(calls[3], "serial")
                self.assertCountEqual(calls[4:], ["worker", "other"])

    def test_checker_limit_preserves_failures(self):
        result, calls = self.run_harness("check_failure", mib="2304")
        self.assertEqual(result.returncode, 17)
        self.assertEqual(len(calls), 1)
        self.assertEqual(json.loads(calls[0])[-4:], ["--process-memory", "2304MiB", "-j", "1"])
        for mode in ("serial", "worker"):
            with self.subTest(mode=mode):
                result, calls = self.run_harness(mode, mib="2304")
                self.assertIn(mode, calls)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn("checker exited 17", result.stderr)

    def test_invalid_checker_limit_before_scratch(self):
        for cap in ("", "0", "01", "-1", "+1", "1 ", "1GiB", "1000000"):
            with self.subTest(cap=cap), tempfile.TemporaryDirectory() as tmp:
                work = Path(tmp) / "unused"
                result, calls = self.run_harness("blocked", mib=cap, work=work)
                self.assertEqual(result.returncode, 2)
                self.assertFalse(work.exists())
                self.assertEqual(calls, [])

    def test_relative_tmpdir_cleanup(self):
        for mode, status in (("normal", 0), ("stage", 19), ("diagnostic", 3)):
            with self.subTest(mode=mode):
                result, _ = self.run_harness(mode, relative=True)
                self.assertEqual(result.returncode, status, result.stderr)

    def test_retained_work(self):
        for mode, status in (("normal", 0), ("stage", 19), ("diagnostic", 3)):
            with self.subTest(mode=mode), tempfile.TemporaryDirectory() as tmp:
                work = Path(tmp) / "reference run"
                result, _ = self.run_harness(mode, work=work, relative=mode != "stage")
                self.assertEqual(result.returncode, status, result.stderr)
                self.assertEqual(work.stat().st_mode & 0o777, 0o700)
                self.assertTrue((work / "cases/main.rt").is_file())
                self.assertTrue((work / "crates").is_file())
                if mode == "stage":
                    self.assertEqual((work / "work/progress").read_text(), "partial build\n")
                elif mode == "diagnostic":
                    self.assertEqual([p.read_text() for p in work.glob("Case*.err")],
                                     ["serial failed\n  detail for serial"])
                    self.assertEqual([p.read_text() for p in work.glob("Case*.out")], ['"valid"\n'])
                else:
                    self.assertEqual(result.stdout, "0 of 4 cases fail\n")
                    self.assertTrue((work / "program").is_file())
                    self.assertEqual((work / "failures").read_text(), "")
                    self.assertTrue((work / "work/src/Lib.antt").is_file())

    def test_retained_verdict_mismatch(self):
        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp) / "run"
            result, _ = self.run_harness("wrong_verdict", work=work)
            self.assertEqual(result.returncode, 1)
            self.assertIn("verdicts/example/b.rt:", (work / "failures").read_text())
            self.assertEqual(list(work.glob("Case*.out")), [])
            self.assertEqual(list(work.glob("Case*.err")), [])

    def test_empty_work(self):
        result, calls = self.run_harness("blocked", work="")
        self.assertEqual(result.returncode, 2)
        self.assertEqual(calls, [])

    def test_work_collision(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            existing = root / "existing"
            existing.mkdir()
            saved = existing / "crates"
            saved.write_text("keep\n")
            link = root / "link"
            link.symlink_to(existing)
            dangling = root / "dangling"
            dangling.symlink_to(root / "absent")
            for work in (existing, saved, link, dangling):
                with self.subTest(work=work.name):
                    result, calls = self.run_harness("blocked", work=work)
                    self.assertNotEqual(result.returncode, 0)
                    self.assertEqual(calls, [])
                    self.assertEqual(list(existing.iterdir()), [saved])
                    self.assertEqual(saved.read_text(), "keep\n")
                    self.assertEqual(link.readlink(), existing)
                    self.assertEqual(dangling.readlink(), root / "absent")
                    self.assertFalse(dangling.exists())

    def test_expected_program_status_and_refusal(self):
        for mode in ("normal", "unused", "noisy"):
            with self.subTest(mode=mode):
                result, calls = self.run_harness(mode)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(result.stdout, "0 of 4 cases fail\n")
                self.assertEqual(result.stderr, "")
                self.assertEqual(calls[0], "serial")
                self.assertCountEqual(calls[1:], ["worker", "other"])

    def test_runner_and_program_preflight(self):
        for mode, status, message in (("blank", 7, "error: RUN_UNDER must name a command"),
                                      ("absent", 127, "error: missing executable program"),
                                      ("noexec", 126, "error: missing executable program")):
            with self.subTest(mode=mode):
                result, calls = self.run_harness(mode, expected=status)
                self.assertNotEqual(result.returncode, 0, result.stdout)
                self.assertIn(message, result.stderr)
                self.assertEqual(calls, [])

    def test_execution_failures_are_not_program_returns(self):
        for mode, status in (("alarm", 142), ("launch", 127), ("timeout", 124), ("closed", 124)):
            with self.subTest(mode=mode):
                result, calls = self.run_harness(mode, expected=status)
                self.assertNotEqual(result.returncode, 0, result.stdout)
                self.assertIn("programs/example/return.rt", result.stderr)
                self.assertEqual(calls, [])

    def test_high_returns_with_runner_arguments_and_input_byte(self):
        for status in (124, 127, 131, 142, 255):
            with self.subTest(status=status):
                result, calls = self.run_harness("high", expected=status)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(result.stdout, "0 of 4 cases fail\n")
                self.assertEqual(result.stderr, "")
                self.assertCountEqual(calls, ["serial", "worker", "other"])

    def test_serial_diagnostic(self):
        prefix = "verdicts/example/a.rt: "
        for mode in ("diagnostic", "silent"):
            with self.subTest(mode=mode):
                result, calls = self.run_harness(mode)
                self.assertEqual(calls, ["serial"])
                self.assertEqual(result.returncode, 3)
                self.assertEqual(result.stdout, "")
                expected = prefix + "checker exited 3\n"
                if mode == "diagnostic":
                    expected += prefix + "serial failed\n" + prefix + "  detail for serial\n"
                self.assertEqual(result.stderr, expected)

    def test_parallel_diagnostics(self):
        result, calls = self.run_harness("parallel")
        self.assertCountEqual(calls, ["serial", "worker", "other"])
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(result.stdout, "")
        # Workers may interleave, but each case must retain its own line order.
        lines = sorted(result.stderr.splitlines(), key=lambda line: line.partition(":")[0])
        self.assertEqual(lines, [
            "verdicts/example/b.rt: checker exited 3",
            "verdicts/example/b.rt: worker failed",
            "verdicts/example/b.rt:   detail for worker",
            "verdicts/example/c.rt: checker exited 17",
            "verdicts/example/c.rt: other failed",
            "verdicts/example/c.rt:   detail for other",
        ])

    def test_expected_output_before_failure(self):
        for case in ("serial", "worker", "od"):
            with self.subTest(case=case):
                result, calls = self.run_harness(case)
                self.assertIn(case, calls)
                self.assertNotEqual(result.returncode, 0, result.stdout)
                self.assertNotIn("0 of 4 cases fail", result.stdout)

    def test_skipped_read_failure(self):
        for mode in ("missing", "unreadable"):
            with self.subTest(mode=mode):
                result, _ = self.run_harness(mode)
                self.assertNotEqual(result.returncode, 0, result.stdout)
                self.assertNotIn("0 of 4 cases fail", result.stdout)

    def test_unexpected_results(self):
        for mode, detail in (("skipped", "cases::case0::needed: refused"),
                             ("wrong_status", "programs/example/return.rt"),
                             ("wrong_verdict", "verdicts/example/b.rt")):
            with self.subTest(mode=mode):
                result, _ = self.run_harness(mode)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn(detail, result.stdout)
                self.assertIn("1 of 4 cases fail", result.stdout)


if __name__ == "__main__":
    unittest.main()
