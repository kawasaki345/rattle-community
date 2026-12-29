"""Check the supplied compiler before bootstrap cleanup, without running it."""
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


DRIVER = Path(__file__).resolve().parents[1] / "rattle/bootstrap.sh"
STEPS = r"""
musl=x86_64-unknown-linux-musl
prepare_jobs() { :; }
crates() { :; }
require_facade() { :; }
require_image_sources() { :; }
build_antt() {
  printf '%s\0' "$given" "$@" > called
  return 17
}
"""


@unittest.skipUnless(sys.platform == "linux", "requires Linux shell tools")
class GivenCompiler(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.cwd = Path(temp.name)
        self.root = self.cwd / "rattle copy"
        (self.root / "bootstrap").mkdir(parents=True)
        shutil.copyfile(DRIVER, self.root / "bootstrap.sh")
        (self.root / "bootstrap/steps.sh").write_text(STEPS)
        self.called = self.root / "called"
        self.build = self.root / "build"
        self.stages = [self.build / f"stage{i}" for i in range(1, 6)]
        for stage in self.stages:
            stage.mkdir(parents=True)
        self.installed = self.build / "rattle"
        self.executable(self.installed)

    def executable(self, path):
        path.write_text("#!/bin/bash\nexit 99\n")
        path.chmod(0o755)

    def invoke(self, *args):
        for stage in self.stages:
            (stage / "old").write_text("kept")
        self.called.unlink(missing_ok=True)
        return subprocess.run(["bash", self.root / "bootstrap.sh", *args], cwd=self.cwd,
                              env={"PATH": os.environ["PATH"]}, capture_output=True, text=True, timeout=5)

    def reject(self, *args, diagnostic="error: supplied compiler"):
        result = self.invoke(*args)
        self.assertEqual(result.returncode, 2, result.stderr)
        self.assertIn(diagnostic, result.stderr)
        self.assertFalse(self.called.exists())
        for stage in self.stages:
            self.assertEqual((stage / "old").read_text(), "kept")
        self.assertTrue(self.installed.is_file())

    def test_usage_before_cleanup(self):
        for args in (("",), (self.installed, "extra")):
            with self.subTest(args=args):
                self.reject(*args, diagnostic="Usage:")

    def test_unusable_files(self):
        empty = self.cwd / "empty"
        empty.touch(mode=0o755)
        text = self.cwd / "plain"
        text.write_text("not executable")
        text.chmod(0o644)
        pipe = self.cwd / "pipe"
        os.mkfifo(pipe, 0o755)
        broken = self.cwd / "broken"
        broken.symlink_to(self.cwd / "missing")
        for path in (self.cwd / "missing", self.cwd / "absent/tool", broken, empty, text, self.cwd, pipe,
                     self.build / "rattle\n"):
            with self.subTest(path=path):
                self.reject(path)

    def test_compiler_in_replaced_directories(self):
        generated = [self.build / (name + suffix) for name in ("call-table", "mounts", "x86-model")
                     for suffix in ("", ".new")]
        for folder in self.stages + generated:
            with self.subTest(folder=folder.name):
                folder.mkdir(exist_ok=True)
                tool = folder / "rattle"
                self.executable(tool)
                self.reject(tool)
                self.assertTrue(tool.is_file())

    def test_compiler_in_stage_zero_outputs(self):
        outputs = ["cargo/standalone/" + name for name in
                   ("Cargo.toml", "Cargo.lock", "crates", "kernels", "tools", "allocator")]
        outputs += ["cargo/antt/Cargo.lock", "cargo/x86_64-unknown-linux-musl/release/antt", "cargo/release/antt"]
        outputs += [f"compiler/{crate}/src/lib.rt" for crate in
                    ("backend/abi/tables/listings", "proving/logic-hashes", "cli/source-hash")]
        for name in outputs:
            with self.subTest(output=name):
                tool = self.build / name
                tool.parent.mkdir(parents=True, exist_ok=True)
                self.executable(tool)
                self.reject(tool)
                self.assertTrue(tool.is_file())

    def test_generated_source_would_truncate_an_alias(self):
        source = self.build / "compiler/cli/source-hash/src/lib.rt"
        source.parent.mkdir(parents=True)
        source.symlink_to(self.installed)
        self.reject(self.installed)

    def test_aliases_into_stages(self):
        # The output parent and the supplied compiler can both be aliases.
        target = self.cwd / "actual build"
        self.build.rename(target)
        self.build.symlink_to(target)
        tool = target / "stage5/rattle"
        alias = self.cwd / "compiler"
        alias.symlink_to(tool)
        self.installed.unlink()
        self.installed.symlink_to(alias)
        for path in (tool, alias, self.installed):
            with self.subTest(path=path):
                self.executable(tool)
                self.reject(path)

    def test_surviving_compiler_uses_the_shortcut(self):
        external = self.cwd / "external compiler"
        newline = self.cwd / "external compiler\n"
        nearby = self.build / "stage10"
        nearby.mkdir()
        self.executable(external)
        self.executable(newline)
        self.executable(nearby / "rattle")
        neighbor = self.build / "cargo/release/antt-old"
        neighbor.parent.mkdir(parents=True)
        self.executable(neighbor)
        alias = self.cwd / "compiler link"
        alias.symlink_to(external)
        transient = self.stages[-1] / "link"
        for path in (self.installed, external.name, newline.name, alias, nearby / "rattle", neighbor, transient):
            with self.subTest(path=path):
                if path == transient:
                    transient.symlink_to(external)
                actual = (self.cwd / path).resolve(strict=True)
                result = self.invoke(path)
                self.assertEqual(result.returncode, 17, result.stderr)
                self.assertEqual(self.called.read_bytes().split(b"\0"), [
                    os.fsencode(actual), b"--config", b"profile.release.lto=false",
                    b"--config", b"profile.release.codegen-units=16", b"",
                ])
                self.assertTrue(actual.is_file())
                for stage in self.stages:
                    self.assertFalse((stage / "old").exists())
