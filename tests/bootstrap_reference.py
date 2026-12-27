"""Exercise the Linux reference harness with a substitute builder and checker."""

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
mkdir -p "$WORK/src"
case $MODE in
  missing) ;;
  unreadable) mkdir "$WORK/skipped" ;;  # Even root cannot read a directory as text.
  skipped) echo 'skipped 7 cases::case0::needed: refused' > "$WORK/skipped" ;;
  unused)
    printf '%s\n' 'skipped 1 core::other: refused' 'skipped 7 cases::case0::unused: refused' > "$WORK/skipped" ;;
  *) : > "$WORK/skipped" ;;
esac
cat > program <<'SH'
#!/bin/bash
echo 'program output'
if [[ $MODE = wrong_status ]]; then exit 3; fi
exit 7
SH
chmod +x program
"""

CHECKER = r"""#!/usr/bin/env python3
import os
from pathlib import Path
import sys

assert sys.argv[1] == "nf" and sys.argv[-1] == "value"
# Identify the case from the source bytes emitted by the harness.
data = Path(sys.argv[-2]).read_text().split("value = verdict [ ")[1]
source = bytes(int(n) for n in data.split("]")[0].split(",") if n.strip())
case = source.splitlines()[0].decode().removeprefix("// ")
answers = {"serial": "valid", "worker": "invalid: wrong type", "other": "valid"}
mode = os.environ["MODE"]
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
    def run_harness(self, mode):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            tests = root / "reference/tests"
            tests.mkdir(parents=True)
            shutil.copyfile(HARNESS, tests / "run.sh")
            (tests / "Verdict.antt.in").touch()
            for path, content in (
                (root / "reference/stage0/stage0.sh", STAGE),
                (root / "antt", CHECKER),
                (root / "od", OD),
                (tests / "programs/example/return.rt", "//= program output\n//= returns 7\n"),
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
            env = {"PATH": f"{root}:{os.environ['PATH']}", "TMPDIR": tmp, "RUN_UNDER": "env", "JOBS": "2",
                   "ANTT": str(root / "antt"), "TRACE": str(trace), "MODE": mode, "REAL_OD": shutil.which("od")}
            result = subprocess.run(["bash", tests / "run.sh"], cwd=root, env=env,
                                    capture_output=True, text=True, timeout=15)
            return result, trace.read_text().splitlines()

    def test_expected_program_status_and_refusal(self):
        for mode in ("normal", "unused", "noisy"):
            with self.subTest(mode=mode):
                result, calls = self.run_harness(mode)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(result.stdout, "0 of 4 cases fail\n")
                self.assertEqual(result.stderr, "")
                self.assertEqual(calls[0], "serial")
                self.assertCountEqual(calls[1:], ["worker", "other"])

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
