"""Exercise Linux recheck dispatch in temporary trees without checking a verdict."""
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest


RATTLE = Path(__file__).resolve().parents[1] / "rattle"
LISTING = "compiler/cli/listing"


class RecheckTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name) / "rattle"
        for file in ("bootstrap/steps.sh", "bazel/rust.bzl", "bootstrap/recheck/caches.sh",
                     "bootstrap/recheck/listing.sh", "bootstrap/recheck/mir.sh"):
            dest = self.root / file
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(RATTLE / file, dest)

        self.manifest("library/core")
        self.manifest("shared")
        self.manifest("compiler/antt", "shared:leaf")
        self.manifest(LISTING, "compiler/antt", "shared:leaf")
        self.sources = ["library/core/src/lib.rt", "build/shared/src/lib.rt",
                        "compiler/antt/src/lib.rt", LISTING + "/src/main.rt"]
        for source in self.sources:
            self.write(source, "source")

        self.output = self.root / "listing"
        self.old = ["listing.work/old", "listing.cache/old", "build/without-antt/old"]
        for file in self.old:
            self.write(file, "kept")
        self.tool("bootstrap/recheck/without-antt.sh", """
touch replacing
mkdir -p "$1"
cp compiler/antt/src/lib.rt "$1/lib.rt"
""")
        self.tool("reference/stage0/stage0.sh", r"""
printf '%s\n' "$@" "$WORK" "$ANTT_CACHE_DIR" "$JOBS" > stage0.args
cat "$2" > stage0.manifest
""")
        self.tool("driver", r"""
printf '%s\n' "$@" > mir.args
tar tf - > mir.files
""")

        self.bin = self.root / "bin"
        self.logic = ["bazel/checked_linux_logic", "compiler/backend_logic", "compiler/logic"]
        for directory in self.logic:
            (self.bin / directory).mkdir(parents=True)
        self.owners = ["library/core/core", "shared/leaf", "compiler/antt/antt", LISTING + "/listing"]
        for owner in self.owners:
            for step in ("contracts", "theorem", "typing", "verdict"):
                (self.bin / f"{owner}.{step}.cache").mkdir(parents=True)

    def write(self, name, contents):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(contents)
        return path

    def tool(self, name, script):
        self.write(name, "#!/bin/bash\nset -euo pipefail\n" + script).chmod(0o755)

    def manifest(self, crate, *deps):
        rows = "".join(f'    "//{dep}",\n' for dep in deps)
        self.write(f"{crate}/BUILD.bazel", f"deps = [\n{rows}]\n")

    def invoke(self, script):
        args = {"caches": [LISTING], "listing": [self.output], "mir": ["./driver", LISTING]}
        return subprocess.run(
            ["bash", f"bootstrap/recheck/{script}.sh", *args[script]], cwd=self.root,
            env={"PATH": os.environ["PATH"], "BIN": str(self.bin), "JOBS": "2", "THREADS": "3"},
            capture_output=True, text=True, timeout=15,
        )

    def assert_blocked(self, diagnostic, scripts=("caches", "mir", "listing")):
        for script in scripts:
            with self.subTest(script=script):
                result = self.invoke(script)
                self.assertIn(diagnostic, result.stderr)
                self.assertNotEqual(result.returncode, 0, result.stderr)
                self.assertEqual(result.stdout, "")
                if script == "mir":
                    self.assertFalse((self.root / "mir.args").exists())
                if script == "listing":
                    self.assertFalse((self.root / "stage0.args").exists())
                    self.assertFalse((self.root / "replacing").exists())
                    for file in self.old:
                        self.assertEqual((self.root / file).read_text(), "kept")

    def test_missing_dependency_after_valid_prefix(self):
        self.manifest("compiler/antt", "shared:leaf", "missing:target")
        self.assert_blocked("missing/BUILD.bazel")

    def test_cycle_after_valid_prefix(self):
        self.manifest("compiler/antt", "shared:leaf", LISTING)
        self.assert_blocked("cycle")

    def test_missing_source_root(self):
        (self.root / LISTING / "src/main.rt").unlink()
        self.assert_blocked(f"missing or ambiguous root for {LISTING}", ("mir", "listing"))

    def test_ambiguous_source_root(self):
        self.write(LISTING + "/src/lib.rt", "source")
        self.assert_blocked(f"missing or ambiguous root for {LISTING}", ("mir", "listing"))

    def test_incomplete_direct_dependencies(self):
        # Complete the graph, then fail after emitting one direct dependency.
        with (self.root / "bootstrap/steps.sh").open("a") as steps:
            steps.write("""
dependencies() {
  [[ $1 != library/core ]] || return 0
  echo library/core
  [[ $1 == compiler/cli/listing ]] || return 0
  if [[ -e first-read ]]; then
    echo 'partial dependencies' >&2
    return 17
  fi
  touch first-read
  echo compiler/antt
}
""")
        for script in ("mir", "listing"):
            (self.root / "first-read").unlink(missing_ok=True)
            self.assert_blocked("partial dependencies", (script,))

    def test_listing_replaces_only_antt(self):
        result = self.invoke("listing")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue((self.root / "build/without-antt/lib.rt").is_file())
        self.assertEqual((self.root / "stage0.args").read_text().splitlines(), [
            "--unproved", f"{self.output}.crates", str(self.output),
            f"{self.output}.work", f"{self.output}.cache", "2",
        ])
        self.assertEqual((self.root / "stage0.manifest").read_text().splitlines(), [
            f"core {self.root}/library/core/src/lib.rt",
            f"leaf {self.root}/build/shared/src/lib.rt core",
            f"antt {self.root}/build/without-antt/lib.rt core leaf",
            f"listing {self.root}/{LISTING}/src/main.rt core antt leaf",
        ])

    def test_mir_sources_and_arguments(self):
        result = self.invoke("mir")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual((self.root / "mir.files").read_text().splitlines(), self.sources)
        self.assertEqual((self.root / "mir.args").read_text().splitlines(), [
            "mir", "--threads", "3", "--library-crates", "core,os,access,heap,global,alloc,std",
            "core=library/core/src/lib.rt", "leaf=build/shared/src/lib.rt,core",
            "antt=compiler/antt/src/lib.rt,core,leaf", f"listing={LISTING}/src/main.rt,core,antt,leaf",
        ])

    def test_logic_then_crate_caches_in_dependency_order(self):
        result = self.invoke("caches")
        self.assertEqual(result.returncode, 0, result.stderr)
        expected = [self.bin / path for path in self.logic]
        for owner in self.owners:
            steps = ["contracts", "theorem", "verdict"]
            if not owner.startswith("library/"):
                steps.insert(2, "typing")
            expected.extend(self.bin / f"{owner}.{step}.cache" for step in steps)
        self.assertEqual(result.stdout.splitlines(), [str(path) for path in expected])


if __name__ == "__main__":
    unittest.main()
