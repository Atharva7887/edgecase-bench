"""Slow, obviously-correct oracle for ere-longest (used only to build the tests).

Parses the pattern into an AST and gives it a set-of-end-positions meaning:
ends(node, i) = every j such that the node can match text[i:j] (anchors look at the whole text).
The leftmost-longest match is the smallest i with a non-empty ends(root, i) and the largest j in it.
"""

CLASSES = {
    "alpha": lambda c: c.isalpha(), "digit": lambda c: c.isdigit(), "alnum": lambda c: c.isalnum(),
    "upper": lambda c: c.isupper(), "lower": lambda c: c.islower(),
    "space": lambda c: c in b" \t\n\r\f\v", "xdigit": lambda c: c in b"0123456789abcdefABCDEF",
    "punct": lambda c: 33 <= c[0] <= 126 and not c.isalnum(),
}
SPECIAL = set(b"\\.[()*+?{|^$")


class Invalid(Exception):
    pass


def parse(p: bytes):
    pos = 0
    n = len(p)

    def alt():
        nonlocal pos
        branches = [concat()]
        while pos < n and p[pos] == ord("|"):
            pos += 1
            branches.append(concat())
        return ("alt", branches) if len(branches) > 1 else branches[0]

    def concat():
        nonlocal pos
        items = []
        while pos < n and p[pos] not in (ord("|"), ord(")")):
            atom = parse_atom()
            while pos < n and p[pos] in b"*+?{":
                if atom[0] in ("bol", "eol"):
                    raise Invalid("quantifier after anchor")
                c = p[pos]
                if c == ord("*"):
                    pos += 1
                    atom = ("rep", atom, 0, None)
                elif c == ord("+"):
                    pos += 1
                    atom = ("rep", atom, 1, None)
                elif c == ord("?"):
                    pos += 1
                    atom = ("rep", atom, 0, 1)
                else:
                    atom = ("rep", atom) + parse_bound()
            items.append(atom)
        return ("cat", items)

    def parse_bound():
        nonlocal pos
        pos += 1  # '{'
        def number():
            nonlocal pos
            start = pos
            while pos < n and 48 <= p[pos] <= 57:
                pos += 1
            if pos == start or pos - start > 3:
                raise Invalid("bad bound")
            return int(p[start:pos])
        lo = number()
        hi = lo
        if pos < n and p[pos] == ord(","):
            pos += 1
            hi = None if (pos < n and p[pos] == ord("}")) else number()
        if pos >= n or p[pos] != ord("}"):
            raise Invalid("bad bound")
        pos += 1
        if lo > 255 or (hi is not None and (hi > 255 or hi < lo)):
            raise Invalid("bad bound")
        return (lo, hi)

    def parse_atom():
        nonlocal pos
        c = p[pos]
        if c in b"*+?{":
            raise Invalid("nothing to repeat")
        if c == ord("("):
            pos += 1
            inner = alt()
            if pos >= n or p[pos] != ord(")"):
                raise Invalid("unbalanced (")
            pos += 1
            return ("group", inner)
        if c == ord("^"):
            pos += 1
            return ("bol",)
        if c == ord("$"):
            pos += 1
            return ("eol",)
        if c == ord("."):
            pos += 1
            return ("set", frozenset(range(256)))
        if c == ord("\\"):
            if pos + 1 >= n:
                raise Invalid("trailing backslash")
            pos += 2
            return ("set", frozenset([p[pos - 1]]))
        if c == ord("["):
            return bracket()
        pos += 1
        return ("set", frozenset([c]))

    def bracket():
        nonlocal pos
        pos += 1
        neg = False
        if pos < n and p[pos] == ord("^"):
            neg = True
            pos += 1
        members = set()
        first = True
        while True:
            if pos >= n:
                raise Invalid("unterminated [")
            c = p[pos]
            if c == ord("]") and not first:
                pos += 1
                break
            first = False
            if p.startswith(b"[:", pos):
                end = p.find(b":]", pos + 2)
                if end < 0:
                    raise Invalid("unterminated class")
                name = p[pos + 2:end].decode("latin-1")
                if name not in CLASSES:
                    raise Invalid("unknown class")
                members |= {b for b in range(256) if b < 128 and CLASSES[name](bytes([b]))}
                pos = end + 2
                if pos < n and p[pos] == ord("-") and pos + 1 < n and p[pos + 1] != ord("]"):
                    raise Invalid("class as range endpoint")
                continue
            lo = c
            pos += 1
            if pos + 1 < n and p[pos] == ord("-") and p[pos + 1] != ord("]"):
                if p.startswith(b"[:", pos + 1):
                    raise Invalid("class as range endpoint")
                hi = p[pos + 1]
                pos += 2
                if hi < lo:
                    raise Invalid("reversed range")
                members |= set(range(lo, hi + 1))
                if pos + 1 < n and p[pos] == ord("-") and p[pos + 1] != ord("]"):
                    raise Invalid("range followed by '-'")
            else:
                members.add(lo)
        if neg:
            members = set(range(256)) - members
        return ("set", frozenset(members))

    tree = alt()
    if pos != n:
        raise Invalid("unbalanced )")
    return tree


def ends(node, i, text, memo=None):
    if memo is None:
        memo = {}
    key = (id(node), i)
    if key in memo:
        return memo[key]
    kind = node[0]
    n = len(text)
    if kind == "set":
        r = {i + 1} if i < n and text[i] in node[1] else set()
    elif kind == "bol":
        r = {i} if i == 0 else set()
    elif kind == "eol":
        r = {i} if i == n else set()
    elif kind == "group":
        r = ends(node[1], i, text, memo)
    elif kind == "alt":
        r = set()
        for b in node[1]:
            r |= ends(b, i, text, memo)
    elif kind == "cat":
        r = {i}
        for item in node[1]:
            nxt = set()
            for j in r:
                nxt |= ends(item, j, text, memo)
            r = nxt
            if not r:
                break
    else:  # rep
        _, sub, lo, hi = node
        cur, r = {i}, set()
        if lo == 0:
            r.add(i)
        seen = {}
        k = 0
        while cur:
            k += 1
            if hi is not None and k > hi:
                break
            nxt = set()
            for j in cur:
                nxt |= ends(sub, j, text, memo)
            if k >= lo:
                r |= nxt
            if hi is None and k >= lo:
                # beyond lo, positions only need visiting once (closure)
                nxt = {j for j in nxt if j not in seen}
                for j in nxt:
                    seen[j] = True
            cur = nxt
            if hi is None and k > lo + n + 2:
                break
    memo[key] = frozenset(r)
    return memo[key]


def search(pattern: bytes, text: bytes):
    tree = parse(pattern)
    memo = {}
    for i in range(len(text) + 1):
        e = ends(tree, i, text, memo)
        if e:
            return (i, max(e))
    return (-1, -1)
