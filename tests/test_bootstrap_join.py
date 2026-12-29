"""Compare saved Named projections without evaluating the generated modules."""

from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from app.bootstrap_join import compare_join


ROOT = Path(__file__).resolve().parents[1]
MARK = b"; indexes = "
INDEXES = "; indexes = λ x. record {impls = empty; heads = empty}}\n".encode()
BRANCH = b"branch [] empty empty"


def named(tree, count=0):
    return f"record {{failures = []; count = {count}; own = λ x. ".encode() + tree + INDEXES


def report(data):
    return {"schema": 1, "status": "equal", "bytes": len(data), "sha256": sha256(data).hexdigest()}


class JoinTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.files = [self.root / name for name in ("private whole", "private left", "private right")]

    def write(self, whole, left, right):
        for path, data in zip(self.files, (whole, left, right)):
            path.write_bytes(data)

    def reject(self):
        with self.assertRaises((OSError, ValueError)):
            compare_join(*self.files)

    def test_empty_table_and_empty_children(self):
        empty = named(b"empty")
        for tree in (b"empty", BRANCH, b"branch [] (branch [] empty empty) empty"):
            with self.subTest(tree=tree):
                self.write(named(tree), named(tree), empty)
                self.assertEqual(compare_join(*self.files), report(named(tree)))
        self.write(empty, empty, named(BRANCH))
        self.reject()
        self.write(named(b"branch [] empty branch [] empty empty"), named(BRANCH), named(BRANCH))
        self.reject()

    def test_large_right_branch_and_split_index_marker(self):
        # Place the separator five bytes before the second 64 KiB boundary.
        offset = 2 * 65536 - 5
        shell = b"branch (%s[]) empty empty"
        token = "7 ∷ ".encode()
        n, rest = divmod(offset - named(shell % b"", 17).index(MARK), len(token))
        right = shell % (b"7" * rest + token * n)
        left = b"branch [] (branch [] empty empty) empty"
        whole = named(b"branch [] (branch [] empty empty) (" + right + b")", 17)
        self.assertEqual(named(right, 17).index(MARK), offset)
        self.write(whole, named(left, 17), named(right, 17))
        self.assertEqual(compare_join(*self.files), report(whole))
        changed = bytearray(named(right, 17))
        changed[changed.rindex(b"7")] = ord("8")
        self.files[2].write_bytes(changed)
        self.reject()

    def test_headers_and_indexes_must_agree(self):
        valid = named(b"empty")
        for path in self.files:
            for bad in (named(b"empty", 42), valid.replace(b"heads", b"headx")):
                with self.subTest(path=path.name, bad=bad):
                    self.write(valid, valid, valid)
                    path.write_bytes(bad)
                    self.reject()

    def test_matching_malformed_records_are_invalid(self):
        valid = named(b"empty")
        for bad in (
            b"", valid[:-1], valid[:-3] + b"\n", valid + valid, valid[:-1] + b"\r\n",
            valid.replace(b"heads", b"he\0ads"), valid.replace(b"impls", b"im\npls"),
            valid.replace(b"failures = []", b"failures = [1]"), named(b"empty", "01"),
            valid.replace("indexes = λ x.".encode(), b"indexes ="),
            valid.replace(MARK, b"; other = "), valid.replace(b"heads", b"heads = empty; indexes"),
        ):
            with self.subTest(bad=bad):
                self.write(bad, bad, bad)
                self.reject()

    def test_wrong_projection_or_extra_tail(self):
        empty = named(b"empty")
        with_right = named(b"branch [] empty (branch [] empty empty)")
        self.write(with_right, with_right, empty)
        self.reject()
        self.write(empty + b"x", empty, empty)
        self.reject()
        self.write(empty, empty, empty.replace(b"heads", b"extra heads"))
        self.reject()

    def test_linked_input(self):
        empty = named(b"empty")
        self.write(empty, empty, empty)
        self.files[2].unlink()
        try:
            self.files[2].symlink_to(self.files[1])
        except (OSError, NotImplementedError):
            self.skipTest("cannot create a local symlink")
        self.reject()

    def test_cli_and_non_file(self):
        whole = named(b"branch [] empty (branch [] empty empty)")
        self.write(whole, named(BRANCH), named(BRANCH))
        for status, expected in ((0, report(whole)), (2, {"schema": 1, "status": "invalid"})):
            if status:
                self.files[1].unlink()
                self.files[1].mkdir()
                self.reject()
            result = subprocess.run([sys.executable, "-B", "-m", "app.bootstrap_join", *self.files],
                                    cwd=ROOT, capture_output=True, timeout=15)
            self.assertEqual((result.returncode, result.stderr), (status, b""))
            self.assertEqual(json.loads(result.stdout), expected)
