# SPDX-License-Identifier: Apache-2.0
"""Recover individual, single-line Translated records from a trusted AnTT print."""

import re
import sys


# Strings in skip reasons can contain brackets, delimiters and escaped quotes.
_TOKEN = re.compile(rb'"(?:[^"\\]|\\.)*"|["{}()\[\];]|' + "∷".encode())
_CLOSE = {b"{": b"}", b"[": b"]", b"(": b")"}
_CONS = " ∷ ".encode()
_FIRST = b"record {failures = []; skipped = "
_NEXT = b"; definitions = "


def records(data: bytes, count: int) -> list[bytes]:
    """Check framing and empty failures for every member before returning any."""
    if type(count) is not int or not 2 <= count <= 4 or not data.endswith(b"[]\n"):
        raise ValueError
    if b"\0" in data or b"\r" in data or data.count(b"\n") != 1:
        raise ValueError
    data.decode("utf-8")
    result = []
    start = 0
    for _ in range(count):
        if not data.startswith(_FIRST, start):
            raise ValueError
        stack = [b"}"]
        definitions = False
        item = start + len(_FIRST)
        for token in _TOKEN.finditer(data, item):
            word = token[0]
            if word in _CLOSE:
                stack.append(_CLOSE[word])
            elif word == b'"':
                raise ValueError
            elif word in _CLOSE.values():
                if stack.pop() != word:
                    raise ValueError
                if not stack:
                    if not definitions or data[item:token.start()] != b"[]":
                        raise ValueError
                    break
            elif len(stack) == 1 and word == b";":
                if definitions or data[item:token.start()] != b"[]" or not data.startswith(_NEXT, token.start()):
                    raise ValueError
                definitions = True
                item = token.start() + len(_NEXT)
            elif len(stack) == 1 and word == _CONS.strip():
                # Require a nonempty head before every top-level cons.
                if not data.startswith(_CONS, token.start() - 1) or not data[item:token.start() - 1].strip():
                    raise ValueError
                item = token.end() + 1
        else:
            raise ValueError
        end = token.end()
        if not data.startswith(_CONS, end):
            raise ValueError
        result.append(data[start:end] + b"\n")
        start = end + len(_CONS)
    if data[start:] != b"[]\n":
        raise ValueError
    return result


if __name__ == "__main__":
    try:
        lines = records(sys.stdin.buffer.read(), int(sys.argv[1]))
    except (IndexError, OSError, ValueError):
        sys.exit("error: invalid or failed MIR translation group")
    sys.stdout.buffer.writelines(lines)
