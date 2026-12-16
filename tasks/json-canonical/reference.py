"""Reference solution for json-canonical (RFC 8785 style canonical JSON)."""
import math
import re
from decimal import Decimal

_NUM = re.compile(r"-?(?:0|[1-9][0-9]*)(?:\.[0-9]+)?(?:[eE][+-]?[0-9]+)?")
_WS = " \t\n\r"
_ESC = {'"': '"', "\\": "\\", "/": "/", "b": "\b", "f": "\f", "n": "\n", "r": "\r", "t": "\t"}
_OUT_ESC = {'"': '\\"', "\\": "\\\\", "\b": "\\b", "\f": "\\f", "\n": "\\n", "\r": "\\r", "\t": "\\t"}


def _fmt_number(x):
    """ECMAScript Number::toString for a finite double (shortest round-trip digits)."""
    if x == 0:
        return "0"
    if x < 0:
        return "-" + _fmt_number(-x)
    _, digs, exp = Decimal(repr(x)).as_tuple()
    n = len(digs) + exp  # value = 0.d1d2... * 10**n
    s = "".join(map(str, digs)).rstrip("0")
    k = len(s)
    if k <= n <= 21:
        return s + "0" * (n - k)
    if 0 < n <= 21:
        return s[:n] + "." + s[n:]
    if -6 < n <= 0:
        return "0." + "0" * (-n) + s
    e = n - 1
    return s[0] + ("." + s[1:] if k > 1 else "") + ("e+" if e >= 0 else "e-") + str(abs(e))


def _fmt_string(s):
    out = ['"']
    for ch in s:
        if ch in _OUT_ESC:
            out.append(_OUT_ESC[ch])
        elif ch < " ":
            out.append(f"\\u{ord(ch):04x}")
        else:
            out.append(ch)
    out.append('"')
    return "".join(out)


def _utf16_key(s):
    return s.encode("utf-16-be")


class _Parser:
    def __init__(self, text):
        self.t = text
        self.i = 0
        self.n = len(text)

    def ws(self):
        t, i, n = self.t, self.i, self.n
        while i < n and t[i] in _WS:
            i += 1
        self.i = i

    def fail(self, why):
        raise ValueError(f"{why} at offset {self.i}")

    def string(self):
        t, n = self.t, self.n
        i = self.i + 1  # past the opening quote
        out = []
        while True:
            if i >= n:
                self.i = i
                self.fail("unterminated string")
            ch = t[i]
            if ch == '"':
                self.i = i + 1
                return "".join(out)
            if ch == "\\":
                if i + 1 >= n:
                    self.i = i
                    self.fail("bad escape")
                e = t[i + 1]
                if e in _ESC:
                    out.append(_ESC[e])
                    i += 2
                    continue
                if e != "u":
                    self.i = i
                    self.fail("bad escape")
                cp = self._hex4(i + 2)
                i += 6
                if 0xD800 <= cp <= 0xDBFF:
                    if t.startswith("\\u", i):
                        lo = self._hex4(i + 2)
                        if 0xDC00 <= lo <= 0xDFFF:
                            out.append(chr(0x10000 + ((cp - 0xD800) << 10) + (lo - 0xDC00)))
                            i += 6
                            continue
                    self.i = i
                    self.fail("lone high surrogate")
                if 0xDC00 <= cp <= 0xDFFF:
                    self.i = i
                    self.fail("lone low surrogate")
                out.append(chr(cp))
                continue
            if ch < " ":
                self.i = i
                self.fail("control character in string")
            if "\ud800" <= ch <= "\udfff":
                self.i = i
                self.fail("surrogate code point in input")
            out.append(ch)
            i += 1

    def _hex4(self, j):
        h = self.t[j:j + 4]
        if len(h) != 4 or any(c not in "0123456789abcdefABCDEF" for c in h):
            self.i = j
            self.fail("bad \\u escape")
        return int(h, 16)

    def number(self):
        m = _NUM.match(self.t, self.i)
        if not m:
            self.fail("bad number")
        text = m.group()
        self.i = m.end()
        x = float(text)
        if math.isinf(x):
            self.fail("number out of range")
        return x

    def literal(self):
        for word, val in (("true", True), ("false", False), ("null", None)):
            if self.t.startswith(word, self.i):
                self.i += len(word)
                return val
        self.fail("unexpected character")

    def scalar(self):
        c = self.t[self.i] if self.i < self.n else ""
        if c == '"':
            return self.string()
        if c == "-" or "0" <= c <= "9":
            return self.number()
        if c in ("t", "f", "n"):
            return self.literal()
        self.fail("expected a value")


_START = object()


def canonicalize(text: str) -> str:
    """Parse strict JSON and return its canonical serialization (iterative: no recursion)."""
    p = _Parser(text)
    # stack frames: [container, pending_key, seen_keys]
    stack = []
    p.ws()
    result = _START
    while True:
        # parse one value (or open a container)
        if p.i < p.n and p.t[p.i] in "[{":
            opener = p.t[p.i]
            p.i += 1
            p.ws()
            if opener == "[":
                frame = [[], None, None]
                if p.i < p.n and p.t[p.i] == "]":
                    p.i += 1
                    value = frame[0]
                else:
                    stack.append(frame)
                    continue
            else:
                frame = [[], None, set()]
                if p.i < p.n and p.t[p.i] == "}":
                    p.i += 1
                    value = ("obj", frame[0])
                else:
                    stack.append(frame)
                    if not (p.i < p.n and p.t[p.i] == '"'):
                        p.fail("expected a key")
                    key = p.string()
                    frame[1] = key
                    p.ws()
                    if not (p.i < p.n and p.t[p.i] == ":"):
                        p.fail("expected ':'")
                    p.i += 1
                    p.ws()
                    if key in frame[2]:
                        p.fail("duplicate key")
                    frame[2].add(key)
                    continue
        else:
            value = p.scalar()
        # attach value to enclosing containers, closing them as needed
        while True:
            if not stack:
                result = value
                break
            frame = stack[-1]
            if frame[2] is None:
                frame[0].append(value)
            else:
                frame[0].append((frame[1], value))
            p.ws()
            c = p.t[p.i] if p.i < p.n else ""
            if c == ",":
                p.i += 1
                p.ws()
                if frame[2] is not None:
                    if not (p.i < p.n and p.t[p.i] == '"'):
                        p.fail("expected a key")
                    key = p.string()
                    p.ws()
                    if not (p.i < p.n and p.t[p.i] == ":"):
                        p.fail("expected ':'")
                    p.i += 1
                    p.ws()
                    if key in frame[2]:
                        p.fail("duplicate key")
                    frame[2].add(key)
                    frame[1] = key
                break
            closer = "]" if frame[2] is None else "}"
            if c != closer:
                p.fail(f"expected ',' or '{closer}'")
            p.i += 1
            stack.pop()
            value = frame[0] if frame[2] is None else ("obj", frame[0])
        if result is not _START:
            break
    p.ws()
    if p.i != p.n:
        p.fail("trailing data")
    return _serialize(result)


def _serialize(root):
    out = []
    # work items: values to emit, or literal strings (tagged) to append
    work = [root]
    while work:
        v = work.pop()
        if isinstance(v, tuple) and v and v[0] == "lit":
            out.append(v[1])
        elif v is True:
            out.append("true")
        elif v is False:
            out.append("false")
        elif v is None:
            out.append("null")
        elif isinstance(v, float):
            out.append(_fmt_number(v))
        elif isinstance(v, str):
            out.append(_fmt_string(v))
        elif isinstance(v, list):
            out.append("[")
            work.append(("lit", "]"))
            for j in range(len(v) - 1, -1, -1):
                work.append(v[j])
                if j:
                    work.append(("lit", ","))
        else:  # ("obj", [(key, value), ...])
            items = sorted(v[1], key=lambda kv: _utf16_key(kv[0]))
            out.append("{")
            work.append(("lit", "}"))
            for j in range(len(items) - 1, -1, -1):
                k, val = items[j]
                work.append(val)
                work.append(("lit", _fmt_string(k) + ":"))
                if j:
                    work.append(("lit", ","))
    return "".join(out)
