"""Check retained assembly pieces as data, without running a program."""

from hashlib import sha256
import json
from pathlib import Path
import struct
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from app.bootstrap_pieces import compare_pieces


ROOT = Path(__file__).resolve().parents[1]


def piece(*words):
    if not words:
        return b"some []\n"
    return ("some (" + "".join(f"{word} ∷ " for word in words) + "[])\n").encode()


def report(count, data):
    return {"schema": 1, "status": "equal", "pieces": count,
            "bytes": len(data), "sha256": sha256(data).hexdigest()}


class PieceTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name)
        self.work = root / "private work"
        self.work.mkdir()
        self.count = self.work / "Count"
        self.first = self.work / "Piece0"
        self.program = root / "private program"
        self.write((10,))

    def write(self, *pieces):
        self.count.write_bytes(f"{len(pieces)}\n".encode())
        for i, words in enumerate(pieces):
            (self.work / f"Piece{i}").write_bytes(piece(*words))
        data = b"".join(struct.pack("<Q", word) for words in pieces for word in words)
        self.program.write_bytes(data)
        return data

    def reject(self):
        with self.assertRaises((OSError, ValueError)):
            compare_pieces(self.work, self.program)

    def test_numeric_order_little_endian_and_group_logs(self):
        data = self.write((0, 10), (), (0x0102030405060708,), *([()] * 7), (2**63, 2**64 - 1))
        for name in ("Piece0.log", "Piece11.out", "PieceGroup0", "PieceGroup8.log"):
            (self.work / name).write_bytes(b"not a raw piece\n")
        before = {p: p.read_bytes() for p in self.work.iterdir()}
        self.assertEqual(compare_pieces(self.work, self.program), report(11, data))
        self.assertEqual({p: p.read_bytes() for p in self.work.iterdir()}, before)
        self.assertEqual(self.program.read_bytes(), data)
        for bad in (data[8:16] + data[:8] + data[16:], data[:-1], data + b"\0", data + bytes(8)):
            self.program.write_bytes(bad)
            self.reject()

    def test_empty_lists_and_exact_inventory(self):
        self.write((), ())
        self.assertEqual(compare_pieces(self.work, self.program), report(2, b""))
        for name in ("Piece2", "Piece19", "Piece00", "Piece01"):
            with self.subTest(name=name):
                extra = self.work / name
                extra.write_bytes(piece())
                self.reject()
                extra.unlink()
        self.first.rename(self.work / "Piece2")
        self.reject()
        (self.work / "Piece2").unlink()
        self.reject()

    def test_count(self):
        for bad in (b"", b"0\n", b"01\n", b"+1\n", b"1", b"1\r\n", b"1\n\n", b"1 \n",
                    b"1\0\n", b"1\n1\n", b"9223372036854775808\n", b"9" * 65537 + b"\n"):
            with self.subTest(count=bad[:24]):
                self.count.write_bytes(bad)
                self.reject()

    def test_piece_format_and_word_limits(self):
        valid = piece(10)
        for bad in (
            b"", b"none\n", valid[:-1], valid[:-2] + b"\n",
            valid + b"\n", valid + piece(), valid[:-1] + b"\r\n", valid[:-1] + b"\0\n",
            valid.replace(b"10 ", b"10"), valid.replace(b" []", b"  []"),
            valid.replace("∷".encode(), b"::"), valid.replace(b"10", b"\xff10"),
            piece("010"), piece("+10"), piece("-10"), piece("1_0"), piece("١٠"),
            piece(2**64), piece(2**64 + 10), b"some (" + b"1" * 65537,
        ):
            with self.subTest(value=bad[:40]):
                self.first.write_bytes(bad)
                self.reject()
        self.program.write_bytes(b"")
        for bad in (b"some ([])\n", b"some []", b"some []\n\n"):
            self.first.write_bytes(bad)
            self.reject()

    def test_split_word_separator_and_tail(self):
        # Split each indicated token across the first 64 KiB read boundary.
        for zeros, last, token in ((10922, 2**64 - 1, b"18446744073709551615"),
                                   (10922, 10, "∷".encode()), (10921, 1000, b"[]")):
            with self.subTest(token=token):
                data = self.write((0,) * zeros + (last,))
                raw = self.first.read_bytes()
                boundary = len(b"some (") + 65536
                offset = raw.rindex(token)
                self.assertTrue(offset < boundary < offset + len(token))
                self.assertEqual(compare_pieces(self.work, self.program), report(1, data))
                self.program.write_bytes(data[:65536] + b"\x01" + data[65537:])
                self.reject()
                self.program.write_bytes(data)
                self.first.write_bytes(raw[:boundary] + b"x" + raw[boundary + 1:])
                self.reject()

    def test_directories_are_not_pieces_or_programs(self):
        for path in (self.first, self.count, self.program):
            saved = path.read_bytes()
            path.unlink()
            path.mkdir()
            self.reject()
            path.rmdir()
            path.write_bytes(saved)

    def test_links(self):
        for path in (self.first, self.count, self.program, self.work):
            saved = self.work.parent / "saved"
            path.rename(saved)
            try:
                path.symlink_to(saved, target_is_directory=path == self.work)
            except (OSError, NotImplementedError):
                self.skipTest("cannot create a local symlink")
            self.reject()
            path.unlink()
            saved.rename(path)

    def test_cli_reports_only_public_fields(self):
        def run(status, expected, *args):
            result = subprocess.run([sys.executable, "-B", "-m", "app.bootstrap_pieces", *args],
                                    cwd=ROOT, capture_output=True, timeout=15)
            self.assertEqual((result.returncode, result.stderr), (status, b""))
            self.assertEqual(json.loads(result.stdout), expected)

        invalid = {"schema": 1, "status": "invalid"}
        run(0, report(1, self.program.read_bytes()), self.work, self.program)
        run(2, invalid, self.work)
        run(2, invalid, self.work, self.program, "private extra")
        self.first.write_bytes(piece("private word"))
        run(2, invalid, self.work, self.program)
