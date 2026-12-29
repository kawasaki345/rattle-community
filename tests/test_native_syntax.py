"""Exercise the native syntax runner and Bazel's shell protocol without compiling Rattle."""
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


SCRIPT = Path(__file__).with_name("native_syntax.sh").resolve()
NAMES = ("errors::mistakes", "deep::expressions_nest", "long::each_round_reads_or_fails",
         "items::many_clauses_fit_on_a_line", "patterns::types")
IDS = [f"{n:016x}" for n in range(10, 10 + len(NAMES))]
LINES = [f"{key} syntax_tests::{name}\n" for key, name in zip(IDS, NAMES)]

COMPILER = r"""#!/bin/bash
set -eu
step=$1 args=" $* "
while [[ $1 != --output ]]; do shift; done
out=$2
if [[ $step == object ]]; then
  [[ $args == *" --baseline "* ]]
else
  [[ $args != *" --baseline "* ]]
fi
if [[ $args == *" --crate-name syntax_tests "* ]]; then
  [[ $args == *" --tests "* ]]
else
  [[ $args != *" --tests "* ]]
fi
case $step in
  object|interface|codegen-interface) : > "$out" ;;
  test-list)
    printf '%s' "$LIST" > "$out"
    if [[ $FAIL = yes ]]; then exit 17; fi ;;
  link)
    [[ $args == *" --unproved "* ]]
    cat > "$out" <<'SH'
#!/bin/bash
set -eu
echo "$1" >> "$TRACE"
exit "$STATUS"
SH
    ;;
  *) exit 18 ;;
esac
"""


@unittest.skipUnless(sys.platform == "linux", "requires Linux shell tools")
class NativeSyntax(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.scratch = self.root / "relative temp"
        self.scratch.mkdir()
        for file in ("bootstrap/steps.sh", "bootstrap/antt-worker.sh", "bazel/rust.bzl", "bazel/run_tests.sh"):
            dest = self.root / file
            dest.parent.mkdir(exist_ok=True)
            shutil.copyfile(SCRIPT.parents[1] / "rattle" / file, dest)
        for crate in ("library/core", "library/std", "compiler/syntax", "compiler/syntax/tests"):
            folder = self.root / crate
            (folder / "src").mkdir(parents=True)
            (folder / "src/lib.rt").touch()
            (folder / "BUILD.bazel").touch()
        (self.root / "compiler/syntax/BUILD.bazel").write_text('deps = ["//library/std"]\n')
        (self.root / "compiler/syntax/tests/BUILD.bazel").write_text('deps = ["//compiler/syntax"]\n')
        self.compiler = self.root / "compiler-stub"
        self.compiler.write_text(COMPILER)
        self.compiler.chmod(0o755)

    def invoke(self, *args, listing="".join(LINES), status=50, fail="no"):
        trace = self.root / "calls"
        trace.write_text("")
        env = {"PATH": os.environ["PATH"], "RATTLE_ROOT": str(self.root), "RATTLE": str(self.compiler),
               "TMPDIR": self.scratch.name, "LIST": listing, "STATUS": str(status),
               "FAIL": fail, "TRACE": str(trace)}
        run = subprocess.run(["bash", SCRIPT, *args], cwd=self.root, env=env,
                             text=True, capture_output=True, timeout=15)
        self.assertEqual(list(self.scratch.iterdir()), [])
        return run, trace.read_text().splitlines()

    def test_selection(self):
        for args, expected in [((), IDS), (("all",), IDS), (("short",), [IDS[0], IDS[-1]])]:
            with self.subTest(args=args):
                run, calls = self.invoke(*args)
                self.assertEqual(run.returncode, 0, run.stderr)
                self.assertEqual(calls, expected)
                self.assertIn(f"{len(expected)} passed, 0 failed", run.stdout)
                self.assertIn(f"{len(expected)} of 5 tests", run.stderr)

    def test_invalid_inventory_never_runs(self):
        first, second = LINES[:2]
        for listing in ("", second, first + second.replace(IDS[1], IDS[0]),
                        first + first.replace(IDS[0], IDS[1]), first.replace(IDS[0], "abc"),
                        first.replace(IDS[0], "x" * 16), first.replace("syntax_tests", "other"),
                        first.replace(NAMES[0], ""), first.rstrip() + " ignored\n"):
            with self.subTest(listing=listing):
                run, calls = self.invoke("short", listing=listing)
                self.assertNotEqual(run.returncode, 0)
                self.assertEqual(calls, [])

    def test_only_protocol_success_passes(self):
        for status in (0, 51, 52, 124, 132, 133):
            with self.subTest(status=status):
                run, calls = self.invoke(listing=LINES[0], status=status)
                self.assertEqual(calls, IDS[:1])
                self.assertNotEqual(run.returncode, 0)
                self.assertIn("0 passed, 1 failed", run.stdout)

    def test_compiler_failure_after_writing_list(self):
        run, calls = self.invoke(fail="yes")
        self.assertEqual(run.returncode, 17)
        self.assertEqual(calls, [])


if __name__ == "__main__":
    unittest.main()
