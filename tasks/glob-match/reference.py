def _tokens(p):
    toks = []
    i, n = 0, len(p)
    while i < n:
        c = p[i]
        seg_start = not toks or toks[-1] == ("lit", "/") or toks[-1] == ("anydirs",)
        if c == "*":
            j = i
            while j < n and p[j] == "*":
                j += 1
            if j - i == 2 and seg_start and (j == n or p[j] == "/"):
                if j == n:
                    toks.append(("anyall",))
                    i = j
                else:
                    toks.append(("anydirs",))
                    i = j + 1
                continue
            if not toks or toks[-1] != ("star",):
                toks.append(("star",))
            i = j
        elif c == "?":
            toks.append(("any",))
            i += 1
        elif c == "\\":
            if i + 1 < n:
                toks.append(("lit", p[i + 1]))
                i += 2
            else:
                toks.append(("lit", "\\"))
                i += 1
        elif c == "[":
            cls = _parse_class(p, i)
            if cls is None:
                toks.append(("lit", "["))
                i += 1
            else:
                tok, i = cls
                toks.append(tok)
        else:
            toks.append(("lit", c))
            i += 1
    return toks


def _parse_class(p, i):
    n = len(p)
    j = i + 1
    neg = False
    if j < n and p[j] == "!":
        neg = True
        j += 1
    items = []
    first = True
    while j < n and (p[j] != "]" or first):
        first = False
        if p[j] == "\\" and j + 1 < n:
            lo = p[j + 1]
            j += 2
        else:
            lo = p[j]
            j += 1
        if j + 1 < n and p[j] == "-" and p[j + 1] != "]":
            if p[j + 1] == "\\" and j + 2 < n:
                hi = p[j + 2]
                j += 3
            else:
                hi = p[j + 1]
                j += 2
            items.append((lo, hi))
        else:
            items.append((lo, lo))
    if j >= n:
        return None
    return ("class", neg, tuple(items)), j + 1


def _char_ok(tok, ch):
    kind = tok[0]
    if kind == "lit":
        return ch == tok[1]
    if ch == "/":
        return False
    if kind == "any":
        return True
    _, neg, items = tok
    inside = any(lo <= ch <= hi for lo, hi in items)
    return inside != neg


def glob_match(pattern, path):
    toks = _tokens(pattern)
    s = path
    n = len(s)
    nxt = [False] * n + [True]  # row for "all tokens consumed"
    for tok in reversed(toks):
        kind = tok[0]
        cur = [False] * (n + 1)
        if kind == "star":
            cur[n] = nxt[n]
            for j in range(n - 1, -1, -1):
                cur[j] = nxt[j] or (s[j] != "/" and cur[j + 1])
        elif kind == "anyall":
            cur[n] = nxt[n]
            for j in range(n - 1, -1, -1):
                cur[j] = nxt[j] or cur[j + 1]
        elif kind == "anydirs":
            cur[n] = nxt[n]
            reach = False
            for j in range(n - 1, -1, -1):
                reach = (s[j] == "/" and nxt[j + 1]) or reach
                cur[j] = nxt[j] or reach
        else:
            for j in range(n):
                cur[j] = nxt[j + 1] and _char_ok(tok, s[j])
        nxt = cur
    return nxt[0]
