"""Exercise opt-in bootstrap scheduling on Linux without invoking a compiler."""
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

RATTLE = Path(__file__).resolve().parents[1] / "rattle"
TRACE = """
crates() { printf '%s\\n' first second third fourth; }
nproc() { echo 4; }
worker() {
  printf '+%s\\n' "$1" >> events
  if [[ $1 = "$fail" ]]; then printf -- '-%s\\n' "$1" >> events; return 17; fi
  sleep 0.06
  printf -- '-%s\\n' "$1" >> events
}
source_step() { worker "$3.$4"; }
optimize_crate() { worker "$3.optimize"; }
trap 'echo exit >> events' EXIT
optimize cc out -O3
echo link >> events
"""


class BootstrapJobs(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name) / "rattle"
        for file in ("bootstrap.sh", "bootstrap/steps.sh", "bazel/rust.bzl"):
            target = self.root / file
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(RATTLE / file, target)
        self.env = os.environ.copy()
        for key in ("RATTLE_BOOTSTRAP_JOBS", "JOBS", "CARGO_BUILD_JOBS"):
            self.env.pop(key, None)

    def shell(self, script, **env):
        return subprocess.run(
            ["bash", "-c", "set -euo pipefail\nsource bootstrap/steps.sh\nprepare_jobs\n" + script],
            cwd=self.root, env={**self.env, **env}, capture_output=True, text=True, timeout=15,
        )

    def test_reject_before_cleanup(self):
        marker = self.root / "build/stage1/old"
        marker.parent.mkdir(parents=True)
        marker.touch()
        for key in ("RATTLE_BOOTSTRAP_JOBS", "JOBS", "CARGO_BUILD_JOBS"):
            for bad in ("", "0", "-1", "02", " 2", "3+1", "10000", "2" * 100):
                env = {**self.env, "RATTLE_BOOTSTRAP_JOBS": "1", key: bad}
                result = subprocess.run(["bash", "bootstrap.sh"], cwd=self.root,
                                        env=env, capture_output=True, text=True, timeout=5)
                self.assertEqual(result.returncode, 2, (key, bad, result.stderr))
                self.assertIn(key + " must", result.stderr)
                self.assertTrue(marker.exists())

    def test_cargo_and_reference(self):
        antt = self.root.parent / "antt"
        antt.mkdir()
        (antt / "Cargo.lock").touch()
        for name, body in {
            "build/cargo/release/cargo": """echo "cargo $*"
if [[ $1 = build ]]; then
  out=$CARGO_TARGET_DIR/x86_64-unknown-linux-musl/release
  mkdir -p "$out"
  touch "$out/antt"
else
  [[ ! -v CARGO_BUILD_JOBS && ! -v RATTLE_BOOTSTRAP_JOBS ]]
fi""",
            "reference/stage0/stage0.sh": """echo "jobs $JOBS"
printf 'sample\\n' | xargs -I {} bash -ec '"$ANTT" nf {} value'
""",
        }.items():
            path = self.root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text("#!/bin/bash\nset -eu\n" + body + "\n")
            path.chmod(0o755)
        script = r"""
build_antt
lay_out_image() {
  mkdir -p "$workspace" build/stage2
  touch "$workspace/Cargo.lock" build/stage2/{antt.shims,rattle.imports}
}
build_image
printf '#!/bin/bash\necho "antt $*"\n' > build/cargo/release/antt
crates() { :; }
compile_with_antt build/stage1
"""
        for jobs, legacy, cargo, expected in (
            ("2", "8", "6", (2, 2)), ("3", "1", "2", (1, 2)), ("9999", "1", "1", (1, 1))
        ):
            result = self.shell(script, RATTLE_BOOTSTRAP_JOBS=jobs, JOBS=legacy, CARGO_BUILD_JOBS=cargo)
            self.assertEqual(result.returncode, 0, result.stderr)
            for action in ("build", "rustc"):
                self.assertIn(f"cargo {action} --jobs {expected[1]} --release", result.stdout)
            self.assertIn(f"jobs {expected[0]}\nantt nf sample value -j 1\n", result.stdout)

        # With JOBS unset a high ceiling must preserve the smaller automatic estimate.
        result = self.shell("nproc() { echo 1; }\n" + script, RATTLE_BOOTSTRAP_JOBS="8")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("jobs 1\nantt nf sample value -j 1\n", result.stdout)

    def check_trace(self, cap, fail=""):
        events = self.root / "events"
        events.write_text("")
        settings = {"RATTLE_BOOTSTRAP_JOBS": str(cap)} if cap else {}
        result = self.shell(TRACE, fail=fail, **settings)
        self.assertEqual(result.returncode == 0, not fail, result.stderr)
        running, completed = set(), set()
        for event in events.read_text().splitlines():
            if event.startswith("+"):
                name = event[1:]
                self.assertNotIn(name, running | completed)
                if name.endswith(".optimize"):
                    self.assertEqual(len([k for k in completed if not k.endswith(".optimize")]), 12)
                running.add(name)
                if cap:
                    self.assertLessEqual(len(running), cap)
            elif event.startswith("-"):
                running.remove(event[1:])
                completed.add(event[1:])
            else:
                self.assertFalse(running, (event, running))
        if fail:
            self.assertIn(fail, completed)
            self.assertNotIn("link", events.read_text())
        else:
            self.assertEqual(len(completed), 16)
            self.assertIn("link", events.read_text())

    def test_worker_ceiling(self):
        for cap in (1, 2, 3, None):
            with self.subTest(cap=cap):
                self.check_trace(cap)

    def test_other_tools_source_steps_without_enabling_bootstrap_options(self):
        result = subprocess.run(
            ["bash", "-c", "set -euo pipefail\nsource bootstrap/steps.sh\n" + TRACE],
            cwd=self.root, env={**self.env, "RATTLE_BOOTSTRAP_JOBS": "invalid", "fail": ""},
            capture_output=True, text=True, timeout=15,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("link", (self.root / "events").read_text())

    def test_failure_drains_siblings(self):
        for step in ("bodies", "interface", "codegen-interface", "optimize"):
            with self.subTest(step=step):
                self.check_trace(3, f"first.{step}")


if __name__ == "__main__":
    unittest.main()
