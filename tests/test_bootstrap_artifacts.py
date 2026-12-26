import hashlib
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from app.bootstrap_artifacts import compare


BINARY = b"\x7fELF\x00synthetic"
DIGEST = hashlib.sha256(BINARY).hexdigest()


class BootstrapArtifactTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.build = Path(tmp.name) / "build"
        self.build.mkdir()
        self.stages = (self.build / "stage4", self.build / "stage5")
        self.installed = self.build / "rattle"
        self.installed.write_bytes(BINARY)
        for stage in self.stages:
            (stage / "obj" / "empty").mkdir(parents=True)
            (stage / "rattle").write_bytes(BINARY)
            (stage / "obj" / "data").write_bytes(b"\x00\xff")
            (stage / ".stamp").touch()

    def reject(self, digest=DIGEST):
        with self.assertRaises((ValueError, OSError)):
            compare(self.build, digest)

    def test_counts_regular_files_once_including_hidden_and_empty_files(self):
        (self.build / "build.log").touch()
        self.assertEqual(compare(self.build, DIGEST), 3)

    def test_same_size_and_mtime_do_not_hide_a_changed_tail(self):
        paths = [stage / "obj" / "data" for stage in self.stages]
        stamp = (1700000000, 1700000000)
        for path in paths:
            path.write_bytes(b"\x00" * (2 ** 20) + b"A")
            os.utime(path, stamp)
        self.assertEqual(compare(self.build, DIGEST), 3)
        with paths[1].open("r+b") as stream:
            stream.seek(-1, os.SEEK_END)
            stream.write(b"B")
        os.utime(paths[1], stamp)
        self.reject()

    def test_truncated_nested_file(self):
        (self.stages[0] / "obj" / "data").write_bytes(b"\x00")
        self.reject()

    def test_asymmetric_entries_in_either_direction(self):
        for stage in self.stages:
            extra = stage / "obj" / "extra"
            with self.subTest(stage=stage, kind="file"):
                extra.touch()
                self.reject()
                extra.unlink()
            with self.subTest(stage=stage, kind="empty directory"):
                extra.mkdir()
                self.reject()
                extra.rmdir()

    def test_file_and_directory_with_same_name(self):
        stamp = self.stages[1] / ".stamp"
        stamp.unlink()
        stamp.mkdir()
        self.reject()

    def test_digest_must_match_exactly(self):
        for digest in ("0" * 64, DIGEST.upper(), DIGEST[:-1], DIGEST + "\n", ""):
            with self.subTest(digest=digest):
                self.reject(digest)

    def test_installation_must_match_both_stages(self):
        changed = BINARY[:-1] + b"!"
        self.installed.write_bytes(changed)
        self.reject()
        self.reject(hashlib.sha256(changed).hexdigest())

    def test_missing_installation(self):
        self.installed.unlink()
        self.reject()

    def test_missing_both_stage_binaries(self):
        for stage in self.stages:
            (stage / "rattle").unlink()
        self.reject()

    def test_empty_binaries_even_with_matching_digest(self):
        for directory in (*self.stages, self.build):
            (directory / "rattle").write_bytes(b"")
        self.reject(hashlib.sha256(b"").hexdigest())

    def replace_with_link(self, path):
        target = self.build.parent / "original"
        path.rename(target)
        try:
            path.symlink_to(target, target_is_directory=target.is_dir())
        except OSError as exc:
            if getattr(exc, "winerror", None) == 1314:
                self.skipTest("Creating symlinks requires Windows privileges")
            raise
        self.reject()

    def test_linked_build_directory(self):
        self.replace_with_link(self.build)

    def test_linked_installation(self):
        self.replace_with_link(self.installed)

    def test_linked_stage(self):
        self.replace_with_link(self.stages[0])

    def test_linked_nested_directory(self):
        self.replace_with_link(self.stages[1] / "obj")

    def test_linked_nested_file(self):
        self.replace_with_link(self.stages[0] / "obj" / "data")

    @unittest.skipUnless(hasattr(os, "mkfifo"), "Requires POSIX FIFOs")
    def test_matching_special_files(self):
        for stage in self.stages:
            os.mkfifo(stage / "obj" / "pipe")
        # Bound the test if a regression opens the FIFO and waits for a writer.
        subprocess.run(
            [sys.executable, "-B", "-X", "utf8", "-c",
             "import sys, unittest\n"
             "from pathlib import Path\n"
             "from app.bootstrap_artifacts import compare\n"
             "with unittest.TestCase().assertRaises((ValueError, OSError)):\n"
             "    compare(Path(sys.argv[1]), sys.argv[2])",
             str(self.build), DIGEST],
            cwd=Path(__file__).resolve().parents[1], check=True, timeout=10,
        )
