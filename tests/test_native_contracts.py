"""Exercise the Linux contract compatibility harness without running a checker."""
from itertools import product
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


SCRIPT = Path(__file__).with_name("native_contracts.sh").resolve()
REFUSAL = (
    "error: in `Rattle.app.crate.closures`: module `Rattle.app.specs`: it is not at hand, "
    "and the part of it from a lower step of the build cannot be used: another build of antt "
    "wrote it. Run that step again with this build of antt\n\nfound 1 error\n"
)
COMPILER = r"""
set -euo pipefail
step=$1
shift
output= contracts= logic= hashes=
while (($#)); do
  case $1 in
    --output) output=$2; shift ;;
    --contracts) contracts=$2; shift ;;
    --logic-hashes) hashes=$2; shift ;;
    --logic) logic=$2; shift ;;
  esac
  shift
done
[[ $hashes -ef $RATTLE_ROOT/bazel-bin/bazel/logic.hashes ]]
[[ $logic == Rattle.example=* && ${logic#*=} -ef $RATTLE_ROOT/logic/example/src ]]
[[ -n $output && ! -e $output && ! -L $output ]]
# The Rattle prover uses a directory beside the requested output.
[[ $output == "$RATTLE_ROOT/"* ]]
mkdir "$output.cache"
# Keep the standalone AnTT cache setting separate as well.
[[ $ANTT_CACHE_DIR == "$RATTLE_ROOT/"* ]]
mkdir -p "$ANTT_CACHE_DIR"
mkdir "$ANTT_CACHE_DIR/probe"
call=$build-$step
case $step in
  contracts) [[ -z $contracts ]] ;;
  theorem)
    [[ -s $contracts ]]
    writer=$(< "$contracts")
    if [[ $writer != "$build" ]]; then
      [[ $writer == prior && $build == current ]]
      call=cross
    fi ;;
  *) exit 17 ;;
esac
echo "$call" >> "$EVENTS"
if [[ $call == cross ]]; then
  case $FAULT in
    accept) echo accepted > "$output"; exit 0 ;;
    residual) touch "$output" ;;
    dangling) ln -s missing "$output" ;;
    wrong) printf '%s' "${REFUSAL/another build/a different build}" >&2; exit 1 ;;
    module) printf '%s' "${REFUSAL/Rattle.app.specs/Rattle.other.specs}" >&2; exit 1 ;;
    extra) printf '%s\n' "$REFUSAL" >&2; exit 1 ;;
  esac
  printf '%s' "$REFUSAL" >&2
  if [[ $FAULT == status ]]; then exit 2; fi
  exit 1
fi
case $FAULT in
  "$call-missing") exit 0 ;;
  "$call-empty") touch "$output"; exit 0 ;;
  "$call-linked") echo "$build" > "$output.data"; ln -s "$output.data" "$output"; exit 0 ;;
  "$call-failed") echo partial > "$output"; exit 1 ;;
esac
echo "$build" > "$output"
"""


@unittest.skipUnless(sys.platform == "linux", "requires Linux shell tools")
class NativeContracts(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix="native contracts ")
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        for folder in ("bazel-bin/bazel", "bazel", "logic/example/src"):
            (self.root / folder).mkdir(parents=True)
        (self.root / "bazel-bin/bazel/logic.hashes").write_text("example\n")
        (self.root / "bazel/BUILD.bazel").write_text(
            'logic(\n    name = "logic",\n    libraries = {\n'
            '        "//logic/example": "Rattle.example",\n    },\n)\n'
        )
        for build in ("prior", "current"):
            binary = self.root / build
            binary.write_text(f"#!/bin/bash\nbuild={build}\n" + COMPILER)
            binary.chmod(0o755)

    def check_run(self, fault="", *, success=False, **overrides):
        events = self.root / "events"
        events.write_text("")
        env = dict(os.environ, RATTLE_ROOT=str(self.root), RATTLE=str(self.root / "current"),
                   RATTLE_PRIOR=str(self.root / "prior"), EVENTS=str(events),
                   FAULT=fault, REFUSAL=REFUSAL, TMPDIR=str(self.root))
        env.update(overrides)
        result = subprocess.run(["bash", SCRIPT], env=env, cwd=self.root,
                                capture_output=True, text=True, timeout=10)
        self.assertEqual(result.returncode == 0, success, result.stderr)
        return events.read_text().splitlines()

    def test_controls_and_cross_build_refusal(self):
        calls = self.check_run(success=True)
        self.assertCountEqual(calls, ["prior-contracts", "prior-theorem",
                                      "current-contracts", "current-theorem", "cross"])
        for build in ("prior", "current"):
            self.assertLess(calls.index(build + "-contracts"), calls.index(build + "-theorem"))

    def test_bad_controls(self):
        for build, step, fault in product(("prior", "current"), ("contracts", "theorem"),
                                          ("missing", "empty", "linked", "failed")):
            call = f"{build}-{step}"
            with self.subTest(call=call, fault=fault):
                self.assertEqual(self.check_run(f"{call}-{fault}")[-1], call)

    def test_bad_cross_build_results(self):
        for fault in ("accept", "residual", "dangling", "wrong", "module", "extra", "status"):
            with self.subTest(fault=fault):
                self.assertIn("cross", self.check_run(fault))

    def test_missing_binary(self):
        for variable in ("RATTLE_PRIOR", "RATTLE"):
            with self.subTest(variable=variable):
                self.assertEqual(self.check_run(**{variable: str(self.root / "missing")}), [])

    def test_identical_binaries(self):
        shutil.copyfile(self.root / "prior", self.root / "current")
        self.assertEqual(self.check_run(), [])


if __name__ == "__main__":
    unittest.main()
