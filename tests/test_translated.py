# SPDX-License-Identifier: Apache-2.0
"""Check grouped MIR output framing without interpreting the AnTT terms."""
import unittest

from rattle.reference.stage0.translated import records


CONS = " ∷ ".encode()
EMPTY = b"record {failures = []; skipped = []; definitions = []}"
NESTED = (
    r'record {failures = []; skipped = (7, (120 ∷ []), "a \" } ∷ record { ; definitions = \\") ∷ []; '
    r'definitions = record {items = [(3, 4)]} ∷ record {items = []} ∷ []}'
).encode()


def line(*values):
    return CONS.join((*values, b"[]\n"))


class TranslatedTests(unittest.TestCase):
    def test_preserve_nested_terms_order_and_duplicates(self):
        for count in (2, 3, 4):
            with self.subTest(count=count):
                values = (NESTED, EMPTY, EMPTY, NESTED)[:count]
                self.assertEqual(records(line(*values), count), [v + b"\n" for v in values])

    def test_expected_count_and_actual_length(self):
        for actual, count in ((0, 0), (1, 1), (5, 5), (1, 2), (2, 3), (4, 2), (2, 2.0)):
            with self.subTest(actual=actual, count=count), self.assertRaises(ValueError):
                records(line(*([EMPTY] * actual)), count)

    def test_exact_single_line_and_list_tail(self):
        good = line(EMPTY, NESTED)
        for data in (b"", b"\n", b" " + good, good[:-1], good[:-3] + b"\n", good + b"\n",
                     good + good, good[:-1] + b"\r\n", good.replace(CONS, CONS.lstrip(), 1),
                     good.replace(CONS, b" ", 1), line(EMPTY, NESTED[:40])):
            with self.subTest(data=data), self.assertRaises(ValueError):
                records(data, 2)
        for byte in (b"\r", b"\n", b"\0", b"\xff"):
            with self.subTest(byte=byte), self.assertRaises(ValueError):
                records(good.replace(b'"a', b'"a' + byte), 2)

    def test_any_failed_member_rejects_the_group(self):
        failed = EMPTY.replace(b"[]", '(7, "refused") ∷ []'.encode(), 1)
        for index in range(4):
            values = [EMPTY] * 4
            values[index] = failed
            with self.subTest(index=index), self.assertRaises(ValueError):
                records(line(*values), 4)

    def test_field_boundaries_and_balancing(self):
        for invalid in (
            EMPTY.replace(b"failures = []; ", b""),
            EMPTY.replace(b"skipped = []; ", b""),
            EMPTY.replace(b"; definitions = []", b""),
            EMPTY.replace(b"; definitions", b" definitions"),
            EMPTY.replace(b"skipped = []", b"skipped = "),
            EMPTY.replace(b"definitions = []", b"definitions = "),
            EMPTY.replace(b"skipped = []", b"skipped = (1, 2)"),
            EMPTY.replace(b"skipped = []", b"skipped = " + CONS + b"[]"),
            EMPTY.replace(b"definitions = []", b"definitions = " + CONS + b"[]"),
            EMPTY.replace(b"definitions = []", b"definitions = a" + CONS + CONS + b"[]"),
            EMPTY.replace(b"skipped = []", b"skipped = a" + CONS + b" " + CONS + b"[]"),
            EMPTY.replace(b"definitions = []", b"definitions = record {items = []}"),
            EMPTY.replace(b"definitions", b"skipped = []; definitions"),
            EMPTY.replace(b"skipped = []; definitions = []", b'skipped = "; definitions = []"'),
            EMPTY[:-1], EMPTY + b"}", EMPTY[:-3] + b'("unterminated)}',
            EMPTY[:-3] + b"([)]}", EMPTY[:-3] + b"record {items = []}",
        ):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                records(line(EMPTY, invalid), 2)
