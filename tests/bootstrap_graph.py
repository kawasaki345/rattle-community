"""Exercise the real bootstrap scripts in a disposable Linux workspace."""
import hashlib
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

RATTLE = Path(__file__).resolve().parents[1] / "rattle"
BOOT = "compiler/cli/bootstrap"
MAIN = "compiler/cli/rattle"


def graph(root, target):
    return subprocess.run(
        ["bash", "-c", 'set -euo pipefail; source bootstrap/steps.sh; crates "$1"', "test", target],
        cwd=root, capture_output=True, text=True, timeout=60,
    )


class BootstrapTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name) / "rattle"
        for file in ("bootstrap.sh", "bootstrap/steps.sh", "bazel/rust.bzl"):
            dest = self.root / file
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(RATTLE / file, dest)
        self.manifest("library/core")
        self.manifest(BOOT)
        self.manifest(MAIN)

    def manifest(self, name, *deps):
        path = self.root / name / "BUILD.bazel"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("deps = [\n" + "".join(f'    "//{d}",\n' for d in deps) + "]\n")

    def assert_blocked(self, target, diagnostic):
        result = graph(self.root, target)
        self.assertNotEqual(result.returncode, 0, result.stdout)
        self.assertIn(diagnostic, result.stderr)
        for path in ("build/stage1/sentinel", "build/rattle"):
            marker = self.root / path
            marker.parent.mkdir(parents=True, exist_ok=True)
            marker.write_text("old")
        run = subprocess.run(["bash", "bootstrap.sh"], cwd=self.root,
                             capture_output=True, text=True, timeout=15)
        self.assertNotEqual(run.returncode, 0)
        self.assertIn(diagnostic, run.stderr)
        self.assertNotIn("Stage 0", run.stdout)
        for path in ("build/stage1/sentinel", "build/rattle"):
            self.assertEqual((self.root / path).read_text(), "old")

    def test_missing_transitive_manifest(self):
        self.manifest(BOOT, "child")
        self.manifest("child", "lost:target")
        self.assert_blocked(BOOT, "lost/BUILD.bazel")

    def test_cycle_in_full_compiler(self):
        self.manifest(MAIN, "child")
        self.manifest("child", MAIN)
        self.assert_blocked(MAIN, "cycle")

    def test_direct_cycle(self):
        self.manifest(BOOT, BOOT)
        self.assert_blocked(BOOT, "cycle")

    def test_shared_dependency_and_label(self):
        self.manifest(BOOT, "left", "right")
        self.manifest("left", "shared:lib")
        self.manifest("right", "shared:lib")
        self.manifest("shared")
        result = graph(self.root, BOOT)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.splitlines(),
                         ["library/core", "shared:lib", "left", "right", BOOT])

    def test_upstream_order(self):
        # Re-measure against upstream before updating these on a sync.
        for target, digest in (
            (BOOT, "bde67a8a17082a81e70ee22286706d6a2f4e3afef33bead44e55a703c8b9f8a7"),
            (MAIN, "a1f3770a45eff1660c94515c87435c92daf84ee9232dee449a1c11f496b4edcc"),
        ):
            with self.subTest(target=target):
                result = graph(RATTLE, target)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(hashlib.sha256(result.stdout.encode()).hexdigest(), digest)


if __name__ == "__main__":
    unittest.main()
