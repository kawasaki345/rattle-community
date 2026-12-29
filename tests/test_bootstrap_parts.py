"""Compare a saved Named result with its header and four trie projections."""

from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from app.bootstrap_join import compare_parts


ROOT = Path(__file__).resolve().parents[1]
# The four without_indexes projections print the normal form of no_items.
NO_ITEMS = (
    "; indexes = λ x. record {limits = record {max_type_depth = 128}; effort = record "
    "{search_depth = 128; max_macro_depth = 128}; count = 0; table = empty; earlier = λ x'. "
    "record {id = 0; name = []; parent = 0; crate = 0; address = []; blocks = []; "
    "visibility = []; attributes = []; uses = []; defines = none; is_extern = false; "
    "is_unsafe = false; is_async = false; is_rust = false; is_const = false; is_final = false; "
    "syntax = A.malformed {s = A.declaration}; bindings = []; globs = []; dependencies = []; "
    "tier = 0; generics = record {parameters = []; inherited = 0; bounds = []; levels = []}; "
    "kind = RattleReference.Names.Items.a_module}; roots = []; definers = []; children = empty; "
    "names = empty; langs = empty; impls = empty; heads = empty}}\n"
).encode()
INDEXES = NO_ITEMS.replace(b"table = empty", b"table = branch [] empty empty")
EMPTY = b"empty"
LEAF = b"branch [] empty empty"
LEFT = b"branch [] (branch [] empty empty) empty"
RIGHT = b"branch [] empty (branch [] empty empty)"


def named(tree, indexes=NO_ITEMS):
    return "record {failures = []; count = 17; own = λ x. ".encode() + tree + indexes


class PartTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.paths = [Path(temp.name) / f"private {name}" for name in
                      ("whole", "header", "first", "second", "third", "fourth")]

    def write(self, whole, first, second=EMPTY, third=EMPTY, fourth=EMPTY):
        data = named(whole, INDEXES)
        self.paths[0].write_bytes(data)
        self.paths[1].write_bytes(named(EMPTY, INDEXES))
        for path, tree in zip(self.paths[2:], (first, second, third, fourth)):
            path.write_bytes(named(tree))
        return {"schema": 1, "status": "equal", "bytes": len(data), "sha256": sha256(data).hexdigest()}

    def reject(self):
        with self.assertRaises((ValueError, OSError)):
            compare_parts(*self.paths)

    def test_empty_root_and_missing_children(self):
        root = "branch (9 ∷ []) empty ".encode()
        for args in (
            (EMPTY, EMPTY), (LEAF, LEAF), (LEFT, LEFT), (RIGHT, LEAF, EMPTY, LEAF),
            (root + b"(" + RIGHT + b")", root + EMPTY, EMPTY, LEAF, LEAF),
        ):
            with self.subTest(whole=args[0]):
                expected = self.write(*args)
                self.assertEqual(compare_parts(*self.paths), expected)

    def test_empty_entry_list_preserves_both_children_in_order(self):
        # Use different subtrees and put the first replacement past 64 KiB.
        a = b"branch (" + "1 ∷ ".encode() * 12000 + b"[]) empty"
        b = "branch (2 ∷ []) empty empty".encode()
        c = b"branch [] (branch [] empty empty)"
        d = RIGHT
        whole = b"branch [] (" + a + b" (" + b + b")) (" + c + b" (" + d + b"))"
        first = b"branch [] (" + a + b" empty) empty"
        expected = self.write(whole, first, b, c + b" empty", d)
        self.assertEqual(compare_parts(*self.paths), expected)
        self.write(whole, first, d, c + b" empty", b)
        self.reject()

    def test_orphans_and_occupied_holes(self):
        for args in (
            (EMPTY, EMPTY, LEAF), (EMPTY, EMPTY, EMPTY, LEAF),
            (LEAF, LEAF, LEAF), (LEAF, LEAF, EMPTY, EMPTY, LEAF),
            (LEAF, RIGHT), (LEFT, b"branch [] (" + RIGHT + b") empty"),
            (RIGHT, LEAF, EMPTY, RIGHT),
        ):
            with self.subTest(args=args):
                self.write(*args)
                self.reject()

    def test_header_and_part_indexes(self):
        self.write(LEAF, LEAF)
        self.paths[1].write_bytes(named(LEAF, INDEXES))
        self.reject()
        for i, path in enumerate(self.paths):
            with self.subTest(index=i):
                self.write(LEAF, LEAF)
                path.write_bytes(path.read_bytes().replace(b"heads = empty", b"heads = branch [] empty empty"))
                self.reject()
        for replacement in (INDEXES, NO_ITEMS.replace(b"search_depth = 128", b"search_depth = 32")):
            self.write(LEAF, LEAF)
            for path in self.paths[2:]:
                path.write_bytes(path.read_bytes().replace(NO_ITEMS, replacement))
            self.reject()

    def test_counts_framing_and_non_files(self):
        self.write(LEFT, LEFT)
        for path in self.paths:
            data = path.read_bytes()
            for bad in (
                data.replace(b"count = 17", b"count = 18"), data.replace(b"failures = []", b"failures = [1]"),
                data[:-1], data + b"\n", data.replace(b"empty", b"em\0pty", 1),
            ):
                with self.subTest(name=path.name):
                    path.write_bytes(bad)
                    self.reject()
            path.unlink()
            path.mkdir()
            self.reject()
            path.rmdir()
            path.write_bytes(data)

    def test_linked_projection(self):
        self.write(EMPTY, EMPTY)
        self.paths[-1].unlink()
        try:
            self.paths[-1].symlink_to(self.paths[-2])
        except (OSError, NotImplementedError):
            self.skipTest("cannot create a local symlink")
        self.reject()

    def test_parts_cli(self):
        def run(status, report, paths):
            result = subprocess.run([sys.executable, "-B", "-m", "app.bootstrap_join", "--parts", *paths],
                                    cwd=ROOT, capture_output=True, timeout=15)
            self.assertEqual((result.returncode, result.stderr), (status, b""))
            self.assertEqual(json.loads(result.stdout), report)

        expected = self.write(RIGHT, LEAF, EMPTY, LEAF)
        invalid = {"schema": 1, "status": "invalid"}
        run(0, expected, self.paths)
        run(2, invalid, self.paths[:-1])
        self.paths[0].write_bytes(named(LEAF, INDEXES))
        run(2, invalid, self.paths)
