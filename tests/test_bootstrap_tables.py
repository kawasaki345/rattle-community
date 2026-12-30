"""Compare trusted saved name tables across Stage 0 layouts."""

from hashlib import sha256
from itertools import product
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from app.bootstrap_tables import compare_tables


ROOT = Path(__file__).resolve().parents[1]
NAME = "Imported_core"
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


def layouts():
    # Distinguish every insertion. The first tail spans multiple 64 KiB blocks.
    a = b"branch (" + "1 ∷ ".encode() * 24000 + b"[]) empty empty"
    b, c, d, e = (f"branch ({i} ∷ []) empty empty".encode() for i in range(2, 6))
    ee, eo, oe, oo = branch(EMPTY, a), branch(LEAF, b), branch(LEFT, c), branch(RIGHT, d)
    even, odd = branch(ee, eo), branch(oe, branch(oo, e))
    first = {"First": branch(branch(ee))}
    middle = {"Second": eo, "Third": branch(oe)}
    last = {"LeftFourth": branch(oo), "RightFourth": e}
    split = {"Header": EMPTY, "HeadFirst": branch(LEFT), "TailFirst": a}
    return {
        1: {"": branch(even, odd)},
        2: {"Left": branch(even), "Right": odd},
        5: {"Header": EMPTY, **first, **middle, "Fourth": branch(oo, e)},
        6: {"Header": EMPTY, **first, **middle, **last},
        7: {**split, **middle, **last},
        10: {**split, "LeftSecond": LEFT, "RightSecond": b,
             "HeadThird": branch(branch(LEFT)), "TailThird": c,
             "HeadLeftFourth": branch(branch(RIGHT)), "TailLeftFourth": d, "RightFourth": e},
    }


TABLES = layouts()
WHOLE = named(TABLES[1][""], INDEXES)


class TableTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory(prefix="private tables ")
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def tree(self, size, name=NAME):
        work = self.root / str(len(list(self.root.iterdir())))
        work.mkdir()
        for prefix, tree in TABLES[size].items():
            indexes = INDEXES if size <= 2 or prefix == "Header" else NO_ITEMS
            (work / (prefix + name)).write_bytes(named(tree, indexes))
        return work

    def report(self, left, right):
        return {"schema": 1, "status": "equal", "bytes": len(WHOLE), "sha256": sha256(WHOLE).hexdigest(),
                "left_parts": left, "right_parts": right}

    def reject(self, left, right, name=NAME):
        with self.assertRaises((OSError, ValueError)):
            compare_tables(left, right, name)

    def test_all_layout_pairs_for_imports_and_finishes(self):
        for name in (NAME, "Crate__App9"):
            left = {n: self.tree(n, name) for n in TABLES}
            right = {n: self.tree(n, name) for n in TABLES}
            for n, m in product(TABLES, repeat=2):
                with self.subTest(name=name, left=n, right=m):
                    self.assertEqual(compare_tables(left[n], right[m], name), self.report(n, m))

    def test_late_differences_and_unconsumed_indexes(self):
        whole, pair, ten = self.tree(1), self.tree(2), self.tree(10)
        # The left half alone would produce the expected index suffix.
        # A discrepancy in the right half must still fail at the end.
        right = pair / ("Right" + NAME)
        right.write_bytes(right.read_bytes().replace(b"heads = empty", b"heads = none"))
        self.reject(ten, pair)
        self.reject(pair, whole)
        for data in (WHOLE.replace(b"heads = empty", b"heads = empts"),
                     WHOLE[:-3] + b" extra}}\n", WHOLE[:-1]):
            (whole / NAME).write_bytes(data)
            self.reject(whole, ten)
            self.reject(ten, whole)
        other = self.tree(1)
        (other / NAME).write_bytes(WHOLE[:-1])
        self.reject(whole, other)

    def test_missing_mixed_and_damaged_projections(self):
        whole = self.tree(1)
        for n in TABLES:
            with self.subTest(size=n):
                work = self.tree(n)
                extra = work / (("First" if n == 1 else "") + NAME)
                extra.write_bytes(WHOLE)
                self.reject(whole, work)
                extra.unlink()
                (work / (next(iter(TABLES[n])) + NAME)).unlink()
                self.reject(work, whole)
        work = self.tree(10)
        tail = work / ("TailLeftFourth" + NAME)
        data = tail.read_bytes()
        for damaged in (b"", data.replace(b"count = 17", b"count = 18"),
                        data.replace(b"failures = []", b"failures = [1]"),
                        data.replace(b"search_depth = 128", b"search_depth = 32")):
            tail.write_bytes(damaged)
            self.reject(whole, work)
        tail.unlink()
        tail.mkdir()
        self.reject(whole, work)

    def test_names_and_work_directories(self):
        left, right = self.tree(1), self.tree(1)
        self.reject(left, left)
        self.reject(left, right / ".." / left.name)
        for bad in ("", "Imported_", "Imported_9", "Crate_a-b", "Crate_π", "core",
                    "Imported_core\n", "../Imported_core", "Imported_core.log"):
            with self.subTest(name=bad):
                if bad and "/" not in bad and "\n" not in bad:
                    for work in (left, right):
                        (work / bad).write_bytes(WHOLE)
                self.reject(left, right, bad)

    def test_exact_case_for_target_and_projection(self):
        whole, pair = self.tree(1), self.tree(2)
        self.reject(whole, pair, "Imported_Core")
        (pair / ("Left" + NAME)).unlink()
        (pair / ("left" + NAME)).write_bytes(named(TABLES[2]["Left"], INDEXES))
        self.reject(whole, pair)

    def test_linked_directory_or_file(self):
        left, right = self.tree(2), self.tree(1)
        alias = self.root / "alias"
        try:
            alias.symlink_to(right, target_is_directory=True)
        except (NotImplementedError, OSError):
            self.skipTest("cannot create a local symlink")
        self.reject(left, alias)
        (right / ("Header" + NAME)).symlink_to("absent")
        self.reject(left, right)
        (right / ("Header" + NAME)).unlink()
        path = right / NAME
        saved = path.rename(right / "saved")
        path.symlink_to(saved)
        self.reject(right, left)

    def test_cli_ignores_unrelated_files_and_preserves_contents(self):
        left, right = self.tree(7), self.tree(10)
        for file in ("Imported_core.log", "FirstImported_core.new", "LeftImported_core2",
                     "RightCrate_core", "StepFirstImported_core", "FirstImported_Core", "unrelated"):
            (left / file).write_bytes(b"private")
        (right / "src").mkdir()
        (right / "src" / NAME).write_bytes(b"unrelated")

        def snapshot():
            return {p: p.read_bytes() if p.is_file() else None for p in self.root.rglob("*")}

        for status, report in ((0, self.report(7, 10)), (2, {"schema": 1, "status": "invalid"})):
            if status:
                (right / ("RightFourth" + NAME)).unlink()
            before = snapshot()
            result = subprocess.run([sys.executable, "-B", "-m", "app.bootstrap_tables", left, right, NAME],
                                    cwd=ROOT, capture_output=True, timeout=15)
            self.assertEqual((result.returncode, result.stderr), (status, b""))
            self.assertEqual(json.loads(result.stdout), report)
            self.assertEqual(snapshot(), before)
