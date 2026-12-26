import io
import json
import os
import subprocess
import sys
import unittest
from contextlib import contextmanager, redirect_stdout
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from app import doctor


def pin_file(name, value):
    original = Path.read_text

    def read(path, *args, **kwargs):
        if path.name != name:
            return original(path, *args, **kwargs)
        if isinstance(value, Exception):
            raise value
        return value

    return patch.object(Path, "read_text", read)


@contextmanager
def linux_checkout(compiler="cc", absent=None, flattened=False):
    """Simulate a stand-alone AnTT source tree on Linux without a Git checkout."""
    tools = {"rustup", "rustc", "cargo", compiler}
    with (
        patch.object(doctor.platform, "system", return_value="Linux"),
        patch.object(doctor.platform, "machine", return_value="x86_64"),
        patch.object(doctor, "linux_info", return_value=(False, 16)),
        patch.object(doctor.shutil, "which", side_effect=tools.__contains__),
        patch.object(doctor, "git", return_value=None),
        patch.object(Path, "is_file", lambda path: not absent or not path.as_posix().endswith(absent)),
        patch.object(Path, "is_symlink", lambda path: not flattened),
    ):
        yield


class DoctorTests(unittest.TestCase):
    def cli(self, *args):
        return subprocess.run(
            [sys.executable, "-B", Path(doctor.__file__), *args],
            env={**os.environ, "PATH": ""}, capture_output=True, text=True, timeout=15,
        )

    def test_inventory(self):
        run = self.cli()
        self.assertEqual(run.returncode, 0, run.stderr)
        data = json.loads(run.stdout)
        self.assertEqual(data["schema"], 1)
        self.assertNotIn("profile", data)
        self.assertEqual(data["pins"], {"rust": "nightly-2026-08-15", "bazel": "9.3.1"})
        self.assertFalse(data["tools_found"]["cargo"])
        self.assertIsNone(data["revision"])
        self.assertGreaterEqual(data["free_disk_gib"], 0)

    def test_default_compiler_and_strict_inventory(self):
        local = doctor.ROOT / "rattle/build/rattle"
        for on_path, present, executable in (
            (True, False, False), (False, True, True), (True, True, True),
            (False, False, False), (False, True, False), (True, True, False),
        ):
            def which(name):
                if name == "rattle" and not on_path:
                    return None
                return f"/private/bin/{name}"

            output = io.StringIO()
            with (
                self.subTest(on_path=on_path, present=present, executable=executable),
                linux_checkout(),
                patch.object(doctor, "linux_info", return_value=(True, 32)),
                patch.object(doctor, "git", side_effect=lambda cmd, *args: "a" * 40 if cmd == "rev-parse" else "false"),
                patch.object(doctor.shutil, "which", which),
                patch.object(Path, "is_file", lambda path: path != local or present),
                patch.object(os, "access", lambda path, mode: path == local and mode == os.X_OK and executable),
                patch.object(subprocess, "Popen", side_effect=AssertionError("executed tool")),
                patch.object(sys, "argv", ["doctor.py", "--strict"]),
                redirect_stdout(output),
            ):
                found = on_path or executable
                self.assertEqual(doctor.main(), 0 if found else 1)
                data = json.loads(output.getvalue())
                self.assertEqual(data["missing"], [] if found else ["rattle"])
                self.assertIs(data["tools_found"]["rattle"], found)
                self.assertNotIn("/private/", output.getvalue())
                self.assertIn("bazel_default_compiler", data)
                compiler = data["bazel_default_compiler"]
                self.assertEqual(compiler["path"], "rattle/build/rattle")
                self.assertIs(compiler["on_path"], on_path)
                self.assertIs(compiler["input_file"], present)
                self.assertIs(compiler["executable"], executable)
                self.assertIn("PATH", compiler["note"])

    def test_default_compiler_files_and_links(self):
        with (
            TemporaryDirectory() as directory,
            patch.object(doctor, "ROOT", Path(directory)),
            # On Windows an uncached platform.system() can itself launch a subprocess.
            patch.object(doctor.platform, "system", return_value="Linux"),
            patch.object(doctor.platform, "machine", return_value="x86_64"),
            patch.object(doctor, "linux_info", return_value=(True, 32)),
            patch.object(doctor, "git", return_value=None),
            patch.object(doctor.shutil, "which", return_value=None),
            patch.object(subprocess, "Popen", side_effect=AssertionError("executed tool")),
        ):
            local = doctor.ROOT / "rattle/build/rattle"
            local.mkdir(parents=True)

            def check(present, executable):
                data = doctor.report()
                self.assertIn("bazel_default_compiler", data)
                compiler = data["bazel_default_compiler"]
                self.assertIs(compiler["input_file"], present)
                self.assertIs(compiler["executable"], executable)
                self.assertNotIn("private-target", json.dumps(data))

            check(False, False)  # A searchable directory cannot supply the file.
            local.rmdir()
            if os.name == "posix":
                target = doctor.ROOT / "private-target"
                local.symlink_to(target)
                check(False, False)
                target.touch(mode=0o600)
                check(True, False)
                target.chmod(0o700)
                check(True, True)
            else:
                local.touch()
                check(True, os.access(local, os.X_OK))
            with patch.object(Path, "is_file", side_effect=PermissionError("private-target")):
                check(False, False)

    def test_missing_tools_in_strict_mode(self):
        run = self.cli("--strict")
        self.assertEqual(run.returncode, 1, run.stderr)
        self.assertIn("cargo", json.loads(run.stdout)["missing"])

    def test_invalid_argument(self):
        for args in [("--install",), ("--profile",), ("--profile", "unknown")]:
            with self.subTest(args=args):
                run = self.cli(*args)
                self.assertEqual(run.returncode, 2)
                self.assertEqual(run.stdout, "")

    def test_pin_errors_are_reported(self):
        for name, key, value in [
            ("rust-toolchain.toml", "rust", FileNotFoundError()),
            ("rust-toolchain.toml", "rust", '[toolchain]\nchannel = "nightly-2026-08-15"\nchannel = 3'),
            ("rust-toolchain.toml", "rust", "[toolchain]\nchannel = 3"),
            ("rust-toolchain.toml", "rust", '[toolchain]\nchannel = "nightly-2026-02-31"'),
            ("rust-toolchain.toml", "rust", '[other]\nchannel = "nightly-2026-08-15"'),
            (".bazelversion", "bazel", PermissionError()),
            (".bazelversion", "bazel", "invalid"),
            (".bazelversion", "bazel", UnicodeError()),
        ]:
            with self.subTest(key=key, value=value), pin_file(name, value):
                data = doctor.report()
                self.assertIsNone(data["pins"][key])
                self.assertIn(name, " ".join(data["missing"]))

    def test_build_cli_without_path(self):
        for args, code in [((), 0), (("--strict",), 1)]:
            with self.subTest(args=args):
                run = self.cli("--profile", "antt-build", *args)
                self.assertEqual(run.returncode, code, run.stderr)
                data = json.loads(run.stdout)
                self.assertEqual(data["profile"], "antt-build")
                self.assertNotIn("bazel_default_compiler", data)
                self.assertTrue(data["limitations"])
                self.assertNotIn("Git revision", data["missing"])
                self.assertIn("cargo", data["missing"])
                self.assertIn("C compiler", " ".join(data["missing"]))
                for tool in ("antt", "rattle", "bash", "bazel"):
                    self.assertNotIn(tool, data["missing"])

    def test_build_without_prebuilt_tools_bazel_pin_or_avx2(self):
        for compiler in ("cc", "clang", "gcc"):
            with (
                self.subTest(compiler=compiler),
                linux_checkout(compiler),
                pin_file(".bazelversion", FileNotFoundError()),
                patch.object(subprocess, "Popen", side_effect=AssertionError("executed tool")),
            ):
                data = doctor.report("antt-build")
                self.assertEqual(data["missing"], [])
                self.assertTrue(data["tools_found"][compiler])
                self.assertIsNone(data["revision"])
                self.assertFalse(data["avx2"])

    def test_incomplete_build_sources(self):
        for case in [
            {"absent": "antt/Cargo.lock"},
            {"absent": "antt/Cargo.toml"},
            {"absent": "antt/crates/antt/src/main.rs"},
            {"absent": "antt/crates/antt-refiner/src/con.rs"},
            {"absent": "antt/crates/antt-bytes/src/hash.rs"},
            {"flattened": True},
        ]:
            with self.subTest(case=case), linux_checkout(**case):
                self.assertTrue(doctor.report("antt-build")["missing"])

    def test_build_requires_rust_pin_and_supported_host(self):
        with linux_checkout(), pin_file("rust-toolchain.toml", ""):
            self.assertIn("rust-toolchain.toml", " ".join(doctor.report("antt-build")["missing"]))
        with linux_checkout(), patch.object(doctor.platform, "machine", return_value="aarch64"):
            self.assertIn("x86-64 Linux", doctor.report("antt-build")["missing"])
        with linux_checkout(), patch.object(doctor.platform, "system", return_value="Windows"):
            self.assertIn("x86-64 Linux", doctor.report("antt-build")["missing"])


if __name__ == "__main__":
    unittest.main()
