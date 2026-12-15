import random
import re
import time

import pytest

from solution import glob_match

CASES = [
    ("**/*.py", "main.py", True), ("*.py", "main.py", True), ("*.py", "src/main.py", False),
    ("**/*.py", "src/main.py", True), ("src/**/test_*.py", "src/test_a.py", True),
    ("src/**/test_*.py", "src/a/b/test_a.py", True), ("src/**", "src/", True), ("src/**", "src", False),
    ("src/**", "src/a/b", True), ("**", "", True), ("**", "a/b/c", True), ("*", "", True),
    ("*", "a/b", False), ("?", "/", False), ("?", "", False), ("a?c", "abc", True), ("a?c", "ac", False),
    ("[abc]", "b", True), ("[!abc]", "d", True), ("[!abc]", "a", False), ("[]]", "]", True),
    ("[]a]", "]", True), ("[]a]", "a", True), ("[!]]", "a", True), ("[!]]", "]", False),
    ("[a-c]", "b", True), ("[a-c]", "d", False), ("[-a]", "-", True), ("[a-]", "-", True),
    ("[a-]", "b", False), ("[/]", "/", False), ("[!a]", "/", False), ("[abc", "[abc", True),
    ("[abc", "a", False), ("x[", "x[", True), ("\\*", "*", True), ("\\*", "a", False), ("\\?", "?", True),
    ("\\[a]", "[a]", True), ("a\\", "a\\", True), ("[\\]]", "]", True), ("[a\\-z]", "-", True),
    ("[a\\-z]", "b", False), ("a**b", "axyb", True), ("a**b", "ax/yb", False), ("***", "abc", True),
    ("***", "a/b", False), ("a/**/b", "a/b", True), ("a/**/b", "a/x/y/b", True), ("a/**/b", "ab", False),
    ("a/**/b", "a/xb", False), ("**/b", "b", True), ("**/b", "x/b", True), ("**/b", "xb", False),
    ("*/b", "/b", True), ("a/*/b", "a//b", True), ("**/**/c", "c", True), ("**/**/c", "x/y/c", True),
    ("[a-z]*", "Abc", False), ("*", "é", True), ("?", "é", True), ("[à-ü]", "é", True),
    ("a/**", "a/", True), ("a/**", "a", False), ("**a", "xa", True), ("**a", "x/a", False),
    ("a**/b", "ax/b", True), ("a**/b", "ax/y/b", False), ("", "", True), ("", "a", False),
    ("a/", "a/", True), ("a/", "a", False), ("*/", "a/", True), ("**/", "a/b/", True), ("**/", "", True),
    ("[z-a]", "m", False), ("[!z-a]", "m", True),
]


@pytest.mark.parametrize("pattern,path,expected", CASES)
def test_cases(pattern, path, expected):
    assert glob_match(pattern, path) is expected


# --- independent oracle: translate to a regex (fine for small inputs) ----------------------
def _to_regex(p):
    out, i, n = [], 0, len(p)
    prev_slash = True  # at a segment start
    while i < n:
        c = p[i]
        if c == "*":
            j = i
            while j < n and p[j] == "*":
                j += 1
            if j - i == 2 and prev_slash and (j == n or p[j] == "/"):
                if j == n:
                    out.append("(?:.*)")
                    i = j
                else:
                    out.append("(?:.*/)?")
                    i = j + 1
                prev_slash = True
                continue
            out.append("[^/]*")
            i = j
            prev_slash = False
            continue
        prev_slash = False
        if c == "?":
            out.append("[^/]")
            i += 1
        elif c == "\\":
            lit = p[i + 1] if i + 1 < n else "\\"
            out.append(re.escape(lit))
            prev_slash = lit == "/"
            i += 2
        elif c == "[":
            j, neg = i + 1, False
            if j < n and p[j] == "!":
                neg, j = True, j + 1
            members, first = [], True
            while j < n and (p[j] != "]" or first):
                first = False
                if p[j] == "\\" and j + 1 < n:
                    lo, j = p[j + 1], j + 2
                else:
                    lo, j = p[j], j + 1
                if j + 1 < n and p[j] == "-" and p[j + 1] != "]":
                    if p[j + 1] == "\\" and j + 2 < n:
                        hi, j = p[j + 2], j + 3
                    else:
                        hi, j = p[j + 1], j + 2
                    members.append((lo, hi))
                else:
                    members.append((lo, lo))
            if j >= n:
                out.append(re.escape("["))
                i += 1
                continue
            alts = "|".join(f"[{re.escape(lo)}-{re.escape(hi)}]" for lo, hi in members if lo <= hi) or "(?!)"
            out.append(f"(?:(?!/)(?!{alts}).)" if neg else f"(?:(?!/)(?:{alts}))")
            i = j + 1
        else:
            out.append(re.escape(c))
            prev_slash = c == "/"
            i += 1
    return "".join(out)


def oracle(pattern, path):
    return re.fullmatch(_to_regex(pattern), path, re.S) is not None


def test_oracle_agrees_with_cases():
    for pattern, path, expected in CASES:
        assert oracle(pattern, path) is expected, (pattern, path)


def test_random_against_oracle():
    rng = random.Random(1234)
    pat_atoms = ["a", "b", "/", "*", "**", "?", "[ab]", "[!a]", "[a-]", "\\*", "["]
    path_chars = ["a", "b", "/", "*", "-", "["]
    for _ in range(4000):
        pattern = "".join(rng.choice(pat_atoms) for _ in range(rng.randint(0, 6)))
        path = "".join(rng.choice(path_chars) for _ in range(rng.randint(0, 8)))
        assert glob_match(pattern, path) is oracle(pattern, path), (pattern, path)


@pytest.mark.parametrize("pattern,path,expected", [
    ("*a" * 12 + "b", "a" * 5000, False),
    ("*a" * 12 + "*", "a" * 5000, True),
    ("**/a/" * 10 + "b", "a/" * 3000 + "c", False),
    ("?" * 100 + "*" + "?" * 99 + "x", "y" * 100_000, False),
    ("[!/]*" * 50 + "z", "q" * 100_000, False),
])
def test_pathological_inputs_are_fast(pattern, path, expected):
    start = time.perf_counter()
    assert glob_match(pattern, path) is expected
    assert time.perf_counter() - start < 3.0
