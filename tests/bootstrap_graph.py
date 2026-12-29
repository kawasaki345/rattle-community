"""Exercise the real bootstrap scripts in a disposable Linux workspace."""
import hashlib
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

RATTLE = Path(__file__).resolve().parents[1] / "rattle"
BOOT = "compiler/cli/bootstrap"
MAIN = "compiler/cli/rattle"
MEMORY = "third_party/llvm-libc/bootstrap/image/memory.rs"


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
        for file in ("bootstrap.sh", "bootstrap/steps.sh", "bootstrap/assembly-limits.sh", "bazel/rust.bzl"):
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
        self.assert_driver_blocked(diagnostic, [])

    def assert_driver_blocked(self, diagnostic, args):
        for path in ("build/stage1/sentinel", "build/rattle"):
            marker = self.root / path
            marker.parent.mkdir(parents=True, exist_ok=True)
            marker.write_text("old")
        run = subprocess.run(["bash", "bootstrap.sh", *args], cwd=self.root,
                             env={"PATH": os.environ["PATH"]},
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

    def write(self, name, contents):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(contents)
        return path

    def compile_reference(self):
        # Record the actual stage0 arguments and manifest without starting AnTT.
        self.write("reference/stage0/stage0.sh", """#!/bin/bash
set -eu
printf '%s\\n' "$@" >> stage0.args
cat "$2" > stage0.manifest
""").chmod(0o755)
        return subprocess.run(
            ["bash", "-c", "set -euo pipefail; source bootstrap/steps.sh; JOBS=1 compile_with_antt out"],
            cwd=self.root, capture_output=True, text=True, timeout=15,
        )

    def compile_source(self, crate):
        script = r"""
set -euo pipefail
source bootstrap/steps.sh
step() { printf '%s\n' "${!#}" > step.root; }
source_step cc out "$1" object
"""
        return subprocess.run(
            ["bash", "-c", script, "test", crate],
            cwd=self.root, capture_output=True, text=True, timeout=15,
        )

    def test_missing_or_ambiguous_root_blocks_dispatch(self):
        self.write("library/core/src/lib.rt", "source")
        lib = BOOT + "/src/lib.rt"
        for paths in ((), (lib, BOOT + "/src/main.rt"), (lib, "build/" + lib)):
            sources = [self.write(path, "source") for path in paths]
            for entry, marker in (("source_step", "step.root"), ("compile_with_antt", "stage0.args")):
                with self.subTest(paths=paths, entry=entry):
                    called = self.root / marker
                    called.unlink(missing_ok=True)
                    result = self.compile_source(BOOT) if entry == "source_step" else self.compile_reference()
                    self.assertEqual((result.returncode != 0, called.exists()), (True, False), result.stderr)
                    self.assertIn(f"missing or ambiguous root for {BOOT}", result.stderr)
            for source in sources:
                source.unlink()

    def test_source_step_uses_generated_root(self):
        self.manifest("shared")
        self.write("build/shared/src/lib.rt", "generated")
        result = self.compile_source("shared:lib")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual((self.root / "step.root").read_text(), "build/shared/src/lib.rt\n")

    def test_reference_rejects_partial_graph_before_stage0(self):
        self.manifest(BOOT, "ready", "child")
        self.manifest("ready")
        for crate in ("library/core", "ready", "child", "lost"):
            self.write(crate + "/src/lib.rt", "source")
        self.write(BOOT + "/src/main.rt", "source")
        for dep, diagnostic in ((BOOT, "cycle"), ("lost:target", "lost/BUILD.bazel")):
            with self.subTest(dep=dep):
                (self.root / "stage0.args").unlink(missing_ok=True)
                self.manifest("child", dep)
                result = self.compile_reference()
                self.assertIn(diagnostic, result.stderr)
                called = (self.root / "stage0.args").exists()
                self.assertEqual((result.returncode != 0, called), (True, False), result.stderr)

    def test_reference_rejects_partial_dependencies_before_stage0(self):
        for crate in ("library/core", "child"):
            self.write(crate + "/src/lib.rt", "source")
        self.write(BOOT + "/src/main.rt", "source")
        # Let crates finish, then fail while writing the last manifest row.
        with (self.root / "bootstrap/steps.sh").open("a") as steps:
            steps.write("""
dependencies() {
  [[ $1 != library/core ]] || return 0
  echo library/core
  [[ $1 == compiler/cli/bootstrap ]] || return 0
  if [[ -e first-read ]]; then
    echo 'partial dependencies' >&2
    return 17
  fi
  touch first-read
  echo child
}
""")
        result = self.compile_reference()
        self.assertIn("partial dependencies", result.stderr)
        self.assertNotEqual(result.returncode, 0, result.stderr)
        self.assertFalse((self.root / "stage0.args").exists())

    def test_reference_manifest_in_dependency_order(self):
        self.manifest(BOOT, "left", "right")
        self.manifest("left", "shared:lib")
        self.manifest("right", "shared:lib")
        self.manifest("shared")
        for path in ("library/core/src/lib.rt", "build/shared/src/lib.rt",
                     "left/src/lib.rt", "right/src/lib.rt", BOOT + "/src/main.rt"):
            self.write(path, "source")
        result = self.compile_reference()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual((self.root / "stage0.args").read_text().splitlines(),
                         ["--unproved", "out.crates", "out"])
        self.assertEqual((self.root / "stage0.manifest").read_text().splitlines(), [
            f"core {self.root}/library/core/src/lib.rt",
            f"lib {self.root}/build/shared/src/lib.rt core",
            f"left {self.root}/left/src/lib.rt core lib",
            f"right {self.root}/right/src/lib.rt core lib",
            f"bootstrap {self.root}/{BOOT}/src/main.rt core left right",
        ])

    def stamp_sources(self):
        script = self.root / "bazel/hash_sources.sh"
        shutil.copyfile(RATTLE / "bazel/hash_sources.sh", script)
        script.chmod(0o755)
        logic = "compiler/proving/logic-hashes"
        stamp = "compiler/cli/source-hash"
        self.manifest(MAIN, logic + ":logic_hashes", stamp + ":compiler_source")
        self.manifest(logic)
        self.manifest(stamp)
        return [
            self.write("library/core/src/lib.rt", "core"),
            self.write(MAIN + "/src/main.rt", "compiler"),
            self.write("compiler/antt-facade/src/lib.rs", "facade"),
            self.write("compiler/antt-facade/src/replay/terms.rs", "first"),
            self.write("build/" + logic + "/src/lib.rt", "generated"),
        ]

    def hash_compiler(self):
        return subprocess.run(
            ["bash", "-c", "set -euo pipefail; source bootstrap/steps.sh; hash_compiler"],
            cwd=self.root, text=True, capture_output=True, timeout=15,
        )

    def test_missing_facade_entry_before_cleanup(self):
        # Keep another Rust source so a nonempty glob alone cannot pass.
        self.stamp_sources()
        entry = "compiler/antt-facade/src/lib.rs"
        (self.root / entry).unlink()
        with (self.root / "bootstrap/steps.sh").open("a") as steps:
            steps.write("\nbuild_antt() { return 17; }\n")
        for args in ([], ["build/rattle"]):
            with self.subTest(args=args):
                self.assert_driver_blocked(entry, args)
        result = self.hash_compiler()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn(entry, result.stderr)
        self.assertEqual(result.stdout, "")

    def image_fixture(self):
        self.write("compiler/antt-facade/src/lib.rs", "facade")
        with (self.root / "bootstrap/steps.sh").open("a") as steps:
            steps.write("\nbuild_antt() { return 17; }\n")
        image = self.root / "bootstrap/image"
        image.mkdir()
        shutil.copyfile(RATTLE / "bootstrap/image/allocator.rs", image / "allocator.rs")
        return image / "memory.rs"

    def test_invalid_image_sources_before_cleanup(self):
        memory = self.image_fixture()
        for kind in ("missing", "empty", "directory", "dangling", "flattened", "flattened-crlf", "missing allocator"):
            path = memory
            if kind == "empty":
                memory.touch()
            elif kind == "directory":
                memory.mkdir()
            elif kind == "dangling":
                memory.symlink_to("../../" + MEMORY)
            elif kind == "flattened":
                memory.write_text("../../" + MEMORY)
            elif kind == "flattened-crlf":
                memory.write_bytes(("../../" + MEMORY + "\r\n").encode())
            elif kind == "missing allocator":
                shutil.copyfile(RATTLE / MEMORY, memory)
                path = memory.with_name("allocator.rs")
                path.unlink()
            for args in ([], ["build/rattle"]):
                with self.subTest(kind=kind, args=args):
                    self.assert_driver_blocked(path.relative_to(self.root).as_posix(), args)
            if memory.is_dir():
                memory.rmdir()
            else:
                memory.unlink(missing_ok=True)

    def test_image_read_failure_before_cleanup(self):
        memory = self.image_fixture()
        shutil.copyfile(RATTLE / MEMORY, memory)
        for name in ("memory.rs", "allocator.rs"):
            path = "bootstrap/image/" + name
            with (self.root / "bootstrap/steps.sh").open("a") as steps:
                steps.write("grep() { if [[ ${!#} == " + path + " ]]; then return 2; fi; command grep \"$@\"; }\n")
            for args in ([], ["build/rattle"]):
                with self.subTest(path=path, args=args):
                    self.assert_driver_blocked(path, args)

    def test_image_source_link_and_copy(self):
        memory = self.image_fixture()
        for kind in ("copy", "link"):
            # The Windows checkout can contain only the Git link text at memory.rs.
            if kind == "copy":
                shutil.copyfile(RATTLE / MEMORY, memory)
            else:
                memory.unlink()
                target = self.root / MEMORY
                target.parent.mkdir(parents=True)
                shutil.copyfile(RATTLE / MEMORY, target)
                memory.symlink_to("../../" + MEMORY)
            for args in ([], ["build/rattle"]):
                with self.subTest(kind=kind, args=args):
                    self.write("build/rattle", "old").chmod(0o755)
                    run = subprocess.run(["bash", "bootstrap.sh", *args], cwd=self.root,
                                         env={"PATH": os.environ["PATH"]},
                                         capture_output=True, text=True, timeout=15)
                    self.assertEqual(run.returncode, 17, run.stderr)
                    self.assertIn("Stage 0", run.stdout)

    def test_compiler_stamp(self):
        sources = self.stamp_sources()
        excluded = [
            self.write("compiler/antt-facade/tests/terms.rs", "tests"),
            self.write("compiler/antt-facade/src/README", "notes"),
            self.write("build/compiler/cli/source-hash/src/lib.rt", "old stamp"),
        ]

        def bootstrap():
            result = self.hash_compiler()
            self.assertEqual(result.returncode, 0, result.stderr)
            return result.stdout

        # Derive the expected input set independently of shell discovery.
        def expected():
            rows = []
            for path in sources:
                logical = path.relative_to(self.root).as_posix().removeprefix("build/")
                rows.append(f"{hashlib.sha256(path.read_bytes()).hexdigest()}  {logical}\n")
            return hashlib.sha256("".join(sorted(rows)).encode()).hexdigest()[:16]

        original = bootstrap()
        for path in excluded:
            path.write_text("edited")
            self.assertEqual(bootstrap(), original, path.name)
        self.write("compiler/antt-facade/src/replay/terms.rs", "second")
        revised = bootstrap()
        self.assertNotEqual(revised, original)
        self.assertEqual(revised, expected())

        # Exercise the real hasher with both Bazel spellings and reversed inputs.
        generated = "compiler/proving/logic-hashes/src/lib.rt"
        for prefix in ("bazel-out/k8-fastbuild/bin/", "bazel-out/k8-opt/bin/external/rattle/"):
            self.write(prefix + generated, "generated")
            args = [prefix + generated, *(p.relative_to(self.root) for p in reversed(sources[:-1]))]
            result = subprocess.check_output(
                ["bazel/hash_sources.sh", *args], cwd=self.root, text=True, timeout=15,
            )
            self.assertEqual(result, revised)
        self.write("build/" + generated, "changed")
        updated = bootstrap()
        self.assertNotEqual(updated, revised)
        self.assertEqual(updated, expected())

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
