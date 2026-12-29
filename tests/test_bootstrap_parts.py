"""Compare a saved Named result with its projections, including nested splits."""

from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from app.bootstrap_join import _CHUNK, compare_parts, compare_seven, compare_six, compare_ten


ROOT = Path(__file__).resolve().parents[1]
# The without_indexes projections print the normal form of no_items.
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


def branch(even=EMPTY, odd=EMPTY):
    def child(tree):
        return EMPTY if tree == EMPTY else b"(" + tree + b")"
    return b"branch [] " + child(even) + b" " + child(odd)


class PartTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.paths = [Path(temp.name) / f"private {name}" for name in
                      ("whole", "header", "first", "second", "third", "fourth")]
        self.six = self.paths[:-1] + [Path(temp.name) / f"private {side} fourth"
                                     for side in ("left", "right")]
        self.seven = self.six[:2] + [Path(temp.name) / "private head",
                                     Path(temp.name) / "private tail"] + self.six[3:]
        splits = ("left second", "right second", "head third", "tail third",
                  "head left fourth", "tail left fourth")
        extra = [Path(temp.name) / f"private {s}" for s in splits]
        self.ten = self.seven[:4] + extra + self.seven[-1:]

    def write(self, whole, first, second=EMPTY, third=EMPTY, fourth=EMPTY):
        return self.save(self.paths, whole, first, second, third, fourth)

    def save(self, paths, whole, *trees):
        data = named(whole, INDEXES)
        paths[0].write_bytes(data)
        paths[1].write_bytes(named(EMPTY, INDEXES))
        for path, tree in zip(paths[2:], trees, strict=True):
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

    def test_six_empty_and_missing_children(self):
        for args in (
            (EMPTY, EMPTY, EMPTY, EMPTY, EMPTY, EMPTY),
            (LEFT, LEFT, EMPTY, EMPTY, EMPTY, EMPTY),
            (RIGHT, LEAF, EMPTY, LEAF, EMPTY, EMPTY),
            (b"branch [] empty (" + RIGHT + b")", LEAF, EMPTY, LEAF, LEAF, EMPTY),
        ):
            with self.subTest(args=args):
                expected = self.save(self.six, *args)
                self.assertEqual(compare_six(*self.six), expected)

    def test_six_nested_replacement_across_chunks(self):
        # Split the index marker in the final projection across a read boundary.
        shell = b"branch (%s[]) empty empty"
        token = "7 ∷ ".encode()
        offset = 2 * _CHUNK - 5
        n, extra = divmod(offset - named(shell % b"").index(b"; indexes = "), len(token))
        right = shell % (b"7" * extra + token * n)
        self.assertEqual(named(right).index(b"; indexes = "), offset)
        fourth = b"branch [] (" + LEAF + b") (" + right + b")"
        whole = b"branch [] (" + RIGHT + b") (branch [] empty (" + fourth + b"))"
        expected = self.save(self.six, whole, LEFT, LEAF, LEAF, LEFT, right)
        self.assertEqual(compare_six(*self.six), expected)
        self.assertEqual(set(self.six[0].parent.iterdir()), set(self.six))
        changed = bytearray(named(right))
        changed[changed.rindex(b"7")] = ord("8")
        self.six[-1].write_bytes(changed)
        with self.assertRaises(ValueError):
            compare_six(*self.six)

    def test_six_orphans_and_occupied_holes(self):
        for args in (
            (EMPTY, EMPTY, EMPTY, EMPTY, EMPTY, LEAF),
            (LEAF, LEAF, EMPTY, EMPTY, LEAF, EMPTY),
            (RIGHT, LEAF, EMPTY, LEAF, EMPTY, LEAF),
            (RIGHT, LEAF, EMPTY, RIGHT, EMPTY, EMPTY),
            (b"branch [] empty (" + RIGHT + b")", LEAF, EMPTY, LEAF, RIGHT, EMPTY),
        ):
            self.save(self.six, *args)
            with self.subTest(args=args), self.assertRaises(ValueError):
                compare_six(*self.six)

    def test_six_count_indexes_and_framing(self):
        self.save(self.six, RIGHT, LEAF, EMPTY, LEAF, EMPTY, EMPTY)
        for path in self.six:
            data = path.read_bytes()
            for bad in (data.replace(b"count = 17", b"count = 18"),
                        data.replace(b"search_depth = 128", b"search_depth = 32"), data[:-1]):
                path.write_bytes(bad)
                with self.subTest(path=path.name), self.assertRaises(ValueError):
                    compare_six(*self.six)
            path.write_bytes(data)
        for path in self.six[-2:]:
            path.write_bytes(named(EMPTY, INDEXES))
        with self.assertRaises(ValueError):
            compare_six(*self.six)

    def test_seven_empty_ancestors_and_siblings(self):
        for whole, head, second, third in (
            (EMPTY, EMPTY, EMPTY, EMPTY), (LEAF, LEAF, EMPTY, EMPTY),
            (RIGHT, LEAF, EMPTY, LEAF), (branch(RIGHT), LEFT, LEAF, EMPTY),
            (branch(LEFT), branch(LEFT), EMPTY, EMPTY),
        ):
            with self.subTest(whole=whole):
                expected = self.save(self.seven, whole, head, EMPTY, second, third, EMPTY, EMPTY)
                self.assertEqual(compare_seven(*self.seven), expected)

    def test_seven_nested_empty_entry_lists_preserve_all_children(self):
        tail = b"branch (" + "7 ∷ ".encode() * 12000 + b"[]) empty empty"
        head = branch(branch(LEFT))
        whole = branch(branch(branch(LEAF, tail), RIGHT), branch(LEAF, branch(EMPTY, LEFT)))
        expected = self.save(self.seven, whole, head, tail, RIGHT, LEFT, LEAF, LEFT)
        self.assertEqual(compare_seven(*self.seven), expected)
        self.assertEqual(set(self.seven[0].parent.iterdir()), set(self.seven))
        self.seven[3].write_bytes(named(tail.replace(b"7", b"8", 1)))
        with self.assertRaises(ValueError):
            compare_seven(*self.seven)

    def test_seven_missing_ancestors_and_occupied_placeholders(self):
        for whole, head, tail, second, third in (
            (EMPTY, EMPTY, LEAF, EMPTY, EMPTY), (LEAF, LEAF, LEAF, EMPTY, EMPTY),
            (LEFT, LEFT, LEAF, EMPTY, EMPTY), (LEAF, LEAF, EMPTY, LEAF, EMPTY),
            (EMPTY, EMPTY, EMPTY, EMPTY, LEAF),
            (LEAF, RIGHT, EMPTY, EMPTY, EMPTY),
            (LEFT, branch(RIGHT), EMPTY, EMPTY, EMPTY),
            (branch(LEFT), branch(branch(RIGHT)), EMPTY, EMPTY, EMPTY),
        ):
            self.save(self.seven, whole, head, tail, second, third, EMPTY, EMPTY)
            with self.subTest(head=head, tail=tail), self.assertRaises(ValueError):
                compare_seven(*self.seven)

    def test_seven_metadata_even_when_tail_is_empty(self):
        self.save(self.seven, LEFT, LEFT, EMPTY, EMPTY, EMPTY, EMPTY, EMPTY)
        for path in self.seven:
            data = path.read_bytes()
            for bad in (data.replace(b"count = 17", b"count = 18"),
                        data.replace(b"failures = []", b"failures = [1]"),
                        data.replace(b"search_depth = 128", b"search_depth = 32"),
                        data.replace(b"heads = empty", b"heads = branch [] empty empty")):
                path.write_bytes(bad)
                with self.subTest(path=path.name), self.assertRaises(ValueError):
                    compare_seven(*self.seven)
            path.write_bytes(data)

    def test_ten_empty_root_and_orphans(self):
        expected = self.save(self.ten, EMPTY, *([EMPTY] * 9))
        self.assertEqual(compare_ten(*self.ten), expected)
        for path in self.ten[3:]:
            path.write_bytes(named(LEAF))
            with self.subTest(orphan=path.name), self.assertRaises(ValueError):
                compare_ten(*self.ten)
            path.write_bytes(named(EMPTY))
        # Existing roots with no even child must not absorb an orphan tail.
        expected = self.save(self.ten, branch(LEAF, branch(EMPTY, RIGHT)), LEFT, EMPTY, EMPTY, EMPTY,
                             LEAF, EMPTY, LEAF, EMPTY, LEAF)
        self.assertEqual(compare_ten(*self.ten), expected)
        for path in (self.ten[5], self.ten[7], self.ten[9]):
            path.write_bytes(named(LEAF))
            with self.subTest(orphan=path.name), self.assertRaises(ValueError):
                compare_ten(*self.ten)
            path.write_bytes(named(EMPTY))

    def test_ten_occupied_placeholders(self):
        whole = branch(RIGHT, branch(LEAF, LEFT))
        expected = self.save(self.ten, whole, LEFT, EMPTY, LEAF, EMPTY,
                             LEFT, EMPTY, LEFT, EMPTY, EMPTY)
        self.assertEqual(compare_ten(*self.ten), expected)
        for path, occupied in ((self.ten[4], RIGHT), (self.ten[6], branch(RIGHT)),
                               (self.ten[8], branch(RIGHT))):
            saved = path.read_bytes()
            path.write_bytes(named(occupied))
            with self.subTest(occupied=path.name), self.assertRaises(ValueError):
                compare_ten(*self.ten)
            path.write_bytes(saved)

    def test_ten_metadata_on_unused_projections(self):
        self.save(self.ten, LEAF, LEAF, *([EMPTY] * 8))
        for path in self.ten[4:10]:
            for bad in (named(EMPTY, INDEXES), named(EMPTY).replace(b"count = 17", b"count = 18"),
                        named(EMPTY).replace(b"max_type_depth = 128", b"max_type_depth = 32")):
                path.write_bytes(bad)
                with self.subTest(path=path.name), self.assertRaises(ValueError):
                    compare_ten(*self.ten)
            path.write_bytes(named(EMPTY))

    def test_ten_nested_reconstruction_and_cli_order(self):
        a, b, c, d, e = (f"branch ({i} ∷ []) empty empty".encode() for i in range(1, 6))
        whole = branch(branch(branch(EMPTY, a), branch(LEAF, b)),
                       branch(branch(LEFT, c), branch(branch(RIGHT, d), e)))
        expected = self.save(self.ten, whole, branch(LEFT), a, LEFT, b, branch(branch(LEFT)), c,
                             branch(branch(RIGHT)), d, e)
        self.assertEqual(compare_ten(*self.ten), expected)
        self.assertEqual(set(self.ten[0].parent.iterdir()), set(self.ten))
        self.check_cli("--ten", 0, expected, self.ten)
        invalid = {"schema": 1, "status": "invalid"}
        swapped = self.ten.copy()
        swapped[7], swapped[9] = swapped[9], swapped[7]
        self.check_cli("--ten", 2, invalid, swapped)
        self.check_cli("--ten", 2, invalid, self.ten[:-1])
        self.check_cli("--seven", 2, invalid, self.ten)

    def check_cli(self, mode, status, report, paths):
        result = subprocess.run([sys.executable, "-B", "-m", "app.bootstrap_join", mode, *paths],
                                cwd=ROOT, capture_output=True, timeout=15)
        self.assertEqual((result.returncode, result.stderr), (status, b""))
        self.assertEqual(json.loads(result.stdout), report)
        self.assertNotIn(b"private", result.stdout)

    def test_parts_cli(self):
        expected = self.write(RIGHT, LEAF, EMPTY, LEAF)
        invalid = {"schema": 1, "status": "invalid"}
        self.check_cli("--parts", 0, expected, self.paths)
        self.check_cli("--parts", 2, invalid, self.paths[:-1])
        self.paths[0].write_bytes(named(LEAF, INDEXES))
        self.check_cli("--parts", 2, invalid, self.paths)

    def test_positional_file_named_like_option(self):
        expected = self.write(EMPTY, EMPTY)
        folder = self.paths[0].parent
        self.paths[2].write_bytes(named(EMPTY, INDEXES))
        for option in ("--parts", "--six", "--seven", "--ten"):
            (folder / option).write_bytes(self.paths[0].read_bytes())
            result = subprocess.run(
                [sys.executable, "-B", "-m", "app.bootstrap_join", option, *self.paths[1:3]],
                cwd=folder, env={**os.environ, "PYTHONPATH": str(ROOT)},
                capture_output=True, timeout=15,
            )
            self.assertEqual((result.returncode, result.stderr), (0, b""))
            self.assertEqual(json.loads(result.stdout), expected)

    def test_six_cli(self):
        whole = b"branch [] empty (branch [] empty (branch [] empty (" + LEFT + b")))"
        expected = self.save(self.six, whole, LEAF, EMPTY, LEAF, LEAF, LEFT)
        invalid = {"schema": 1, "status": "invalid"}
        self.check_cli("--six", 0, expected, self.six)
        self.check_cli("--six", 2, invalid, self.six[:-2] + self.six[-2:][::-1])
        self.check_cli("--six", 2, invalid, self.six[:-1])
        self.check_cli("--parts", 2, invalid, self.six)
        self.six[-1].unlink()
        self.six[-1].mkdir()
        self.check_cli("--six", 2, invalid, self.six)

    def test_seven_cli(self):
        whole = branch(branch(RIGHT, LEFT))
        expected = self.save(self.seven, whole, branch(LEFT), LEAF, LEFT, EMPTY, EMPTY, EMPTY)
        invalid = {"schema": 1, "status": "invalid"}
        self.check_cli("--seven", 0, expected, self.seven)
        swapped = self.seven.copy()
        swapped[3], swapped[4] = swapped[4], swapped[3]
        self.check_cli("--seven", 2, invalid, swapped)
        self.check_cli("--seven", 2, invalid, self.seven[:-1])
        self.check_cli("--six", 2, invalid, self.seven)
