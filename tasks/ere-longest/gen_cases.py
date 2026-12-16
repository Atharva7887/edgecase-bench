"""Build tests/cases.txt for ere-longest from the slow oracle (oracle.py).

Each line: <category> <hex pattern> <hex text> <start> <end>   (or "ERR" instead of start/end)
Then compiles reference.cpp in the sandbox image and checks it agrees on every line.
Run from the repo root: python tasks/ere-longest/gen_cases.py
"""
import random
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
from oracle import Invalid, search  # noqa: E402

HAND = [
    # POSIX leftmost-longest vs Perl leftmost-first
    ("posix", b"a|ab", b"abc"), ("posix", b"(a|ab)(c|bcd)", b"abcd"), ("posix", b"(a|ab)(bc|c)", b"abc"),
    ("posix", b"x*|y+", b"yyy"), ("posix", b"(a*)+b|a+", b"aaa"), ("posix", b"a+?", b"aaa"),
    ("posix", b"a*?b", b"aab"), ("posix", b"(wee|week)(knights|night)", b"weeknights"),
    ("posix", b"(a|b)*?c|a+", b"abab"), ("posix", b"(|a)+", b"aaa"), ("posix", b"(a|)+b", b"aab"),
    ("posix", b"b|ab|aab", b"xaab"), ("posix", b"(..|...)*", b"aaaaaaa"), ("posix", b"a{1,2}?", b"aaa"),
    # empty matches and leftmost
    ("empty", b"x*", b"aaa"), ("empty", b"", b"abc"), ("empty", b"", b""), ("empty", b"()", b"a"),
    ("empty", b"a*", b""), ("empty", b"b*", b"ab"), ("empty", b"(a|)", b"ba"), ("empty", b"a|", b"ba"),
    ("empty", b"|a", b"ab"), ("empty", b"a||b", b"cb"),
    # anchors anywhere
    ("anchor", b"^a", b"ba"), ("anchor", b"a$", b"aba"), ("anchor", b"^$", b""), ("anchor", b"^$", b"a"),
    ("anchor", b"$", b"abc"), ("anchor", b"^", b"abc"), ("anchor", b"a^b", b"ab"), ("anchor", b"a$b", b"ab"),
    ("anchor", b"(^a|b)+", b"abab"), ("anchor", b"(a|^)b", b"b"), ("anchor", b"x|$", b"ab"),
    ("anchor", b"(^|a)(b|$)", b"ab"), ("anchor", b"a*$", b"baab"), ("anchor", b"(a$)*", b"aa"),
    ("anchor", b"$a", b"a"), ("anchor", b"^*", b"a"), ("anchor", b"a(^)*", b"a"),
    # dot, escapes, ordinary specials
    ("escape", b".", b"\n"), ("escape", b"a.c", b"a\x00c"), ("escape", b"\\.", b"a.b"), ("escape", b"\\*", b"a*"),
    ("escape", b"\\\\", b"a\\b"), ("escape", b"\\a", b"ba"), ("escape", b"]", b"a]"), ("escape", b"}", b"}"),
    ("escape", b"a}", b"a}"), ("escape", b"\\{", b"{"), ("escape", b"\\", b"\\"), ("escape", b"\xff", b"a\xff"),
    ("escape", b"\\|", b"|"), ("escape", b"\\(a\\)", b"(a)"), ("escape", b"\\^\\$", b"^$"),
    # brackets
    ("bracket", b"[]a]", b"]"), ("bracket", b"[]a]+", b"a]a]"), ("bracket", b"[^]a]", b"]ab"),
    ("bracket", b"[a-]", b"-"), ("bracket", b"[-a]", b"x-"), ("bracket", b"[a\\]", b"\\"),
    ("bracket", b"[a\\]]", b"\\]"), ("bracket", b"[\\n]", b"n"), ("bracket", b"[[]", b"["),
    ("bracket", b"[a-c-]", b"-"), ("bracket", b"[]-a]", b"^"), ("bracket", b"[--/]", b"."),
    ("bracket", b"[^a]", b"\n"), ("bracket", b"[^a]", b"\xff"), ("bracket", b"[.]", b"a."),
    ("bracket", b"[*+?{|()^$]+", b"a*+?{|()^$b"), ("bracket", b"[[:digit:]]+", b"ab123c"),
    ("bracket", b"[[:alpha:][:digit:]]+", b"-ab12-"), ("bracket", b"[^[:space:]]+", b" \t\nab\v"),
    ("bracket", b"[[:upper:]x]+", b"aXBxC"), ("bracket", b"[[:punct:]]+", b"ab!/~`c"),
    ("bracket", b"[[:xdigit:]]+", b"xfF09g"), ("bracket", b"[[:alnum:]]", b"\xe9a"),
    ("bracket", b"[[:space:]]+", b"a \t\n\r\f\vb"), ("bracket", b"[[:lower:]]+", b"ABcdE"),
    ("bracket", b"[a-a]", b"a"), ("bracket", b"[\x01-\xff]", b"\x00\x80"), ("bracket", b"[^\x00-\xfe]", b"a\xff"),
    ("bracket", b"[:alpha:]", b"x:"), ("bracket", b"[a[:digit:]b]+", b"1a2b3"), ("bracket", b"[]]", b"]"),
    ("bracket", b"[^]]", b"]a"), ("bracket", b"[]-]", b"-"), ("bracket", b"[[.a.]]", b".]"),
    # bounds and stacked quantifiers
    ("bound", b"a{2}", b"aaaaa"), ("bound", b"a{2,}", b"aaaaa"), ("bound", b"a{2,3}", b"aaaaa"),
    ("bound", b"a{0}", b"aaa"), ("bound", b"a{0,0}b", b"ab"), ("bound", b"(ab){1,2}", b"ababab"),
    ("bound", b"a{,2}", b"a"), ("bound", b"a**", b"aaa"), ("bound", b"a+*", b"aaa"), ("bound", b"a?*", b"aaa"),
    ("bound", b"a{1}{2}", b"aaa"), ("bound", b"a{2}{2}", b"aaaaa"), ("bound", b"(a{2}){2,}b", b"aaaaab"),
    ("bound", b"a{255}", b"a" * 300), ("bound", b"(a|b){3,5}c", b"ababab" + b"c"), ("bound", b"a{010}", b"a" * 12),
    ("bound", b"(a*){2,3}", b"aaa"), ("bound", b"(a|ab){2}c", b"aabc"),
]

INVALID = [
    b"*", b"+a", b"?", b"{1}", b"a|*", b"(*a)", b"(|*)", b"^*", b"$+", b"a$?", b"^{2}", b"(", b"a(", b"(a",
    b")", b"a)", b"())", b"[", b"[a", b"[]", b"[^]", b"[^", b"[z-a]", b"[a-c-e]", b"[[:alpha:]-z]",
    b"[a-[:digit:]]", b"[[:foo:]]", b"[[:alpha:]", b"[[:alpha]", b"\\", b"a\\", b"a{", b"a{1", b"a{1,",
    b"a{1,2", b"a{x}", b"a{-1}", b"a{ 1}", b"a{1 }", b"a{2,1}", b"a{256}", b"a{0,256}", b"a{1000}",
    b"a{1,2,3}", b"a{,}", b"a{}", b"a|{", b"({1})", b"a**{", b"x{0001}",
]

ATOMS = [b"a", b"b", b"c", b".", b"[ab]", b"[^a]", b"[]a]", b"[a-c]", b"\\.", b"^", b"$", b"()"]


def rand_pattern(rng, depth=0):
    parts = []
    for _ in range(rng.randint(1, 4)):
        r = rng.random()
        if r < 0.15 and depth < 3:
            atom = b"(" + rand_pattern(rng, depth + 1) + b")"
        else:
            atom = rng.choice(ATOMS)
        if atom not in (b"^", b"$") and rng.random() < 0.45:
            atom += rng.choice([b"*", b"+", b"?", b"{2}", b"{0,2}", b"{1,}", b"{2,3}", b"*?", b"+*", b"{0}"])
        parts.append(atom)
    out = b"".join(parts)
    if rng.random() < 0.35:
        out += b"|" + (rand_pattern(rng, depth + 1) if rng.random() < 0.8 else b"")
    return out


def rand_text(rng):
    return bytes(rng.choice(b"aabbc.\n]") for _ in range(rng.randint(0, 12)))


def expect(p, t):
    try:
        return search(p, t)
    except Invalid:
        return None


DRIVER = r"""
#include <bits/stdc++.h>
#include "solution.cpp"
static std::string unhex(const std::string& h) {
    std::string s;
    for (size_t i = 0; i + 1 < h.size(); i += 2) s.push_back((char)std::stoi(h.substr(i, 2), nullptr, 16));
    return s;
}
int main() {
    std::string cat, hp, ht, a, b;
    while (std::cin >> cat >> hp >> ht >> a) {
        if (a != "ERR") std::cin >> b;
        if (hp == "-") hp = "";
        if (ht == "-") ht = "";
        try {
            auto r = ere_search(unhex(hp), unhex(ht));
            std::cout << r.first << " " << r.second << "\n";
        } catch (const std::invalid_argument&) {
            std::cout << "ERR\n";
        }
    }
}
"""


def main():
    rng = random.Random(20261216)
    lines = []

    def emit(cat, p, t):
        r = expect(p, t)
        want = "ERR" if r is None else f"{r[0]} {r[1]}"
        lines.append(f"{cat} {p.hex() or '-'} {t.hex() or '-'} {want}")
        return r

    for cat, p, t in HAND:
        emit(cat, p, t)
    for p in INVALID:
        r = emit("invalid", p, b"abc")
        assert r is None, p
    n = 0
    while n < 1500:
        p = rand_pattern(rng)
        if expect(p, b"") is None:
            continue
        emit("random", p, rand_text(rng))
        n += 1
    pool = b"ab()|*+?{}[]^$.\\-:0123,"
    n = 0
    while n < 500:  # raw byte soup: mostly invalid, sometimes odd but valid parses
        p = bytes(rng.choice(pool) for _ in range(rng.randint(1, 8)))
        emit("soup", p, rand_text(rng))
        n += 1
    out = HERE / "tests" / "cases.txt"
    out.parent.mkdir(exist_ok=True)
    out.write_text("\n".join(lines) + "\n", encoding="ascii", newline="\n")

    # cross-check the C++ reference inside the sandbox image
    work = HERE / ".xcheck"
    work.mkdir(exist_ok=True)
    (work / "solution.cpp").write_text((HERE / "reference.cpp").read_text(encoding="utf-8"), encoding="utf-8")
    (work / "driver.cpp").write_text(DRIVER, encoding="utf-8")
    (work / "cases.txt").write_text("\n".join(lines) + "\n", encoding="ascii", newline="\n")
    cmd = ["docker", "run", "--rm", "-i", "--network", "none", "-v", f"{work.resolve()}:/w", "-w", "/w",
           "edgecase-bench-sandbox:1", "sh", "-c",
           "g++ -std=c++17 -O2 -fsanitize=undefined,address -o /tmp/d driver.cpp && /tmp/d < cases.txt"]
    got = subprocess.run(cmd, capture_output=True, text=True, check=True).stdout.split("\n")
    bad = 0
    for line, g in zip(lines, got):
        want = " ".join(line.split()[3:])
        if want != g.strip():
            bad += 1
            if bad <= 15:
                cat, hp, ht = line.split()[:3]
                print("DISAGREE", cat, bytes.fromhex(hp if hp != "-" else ""), bytes.fromhex(ht if ht != "-" else ""),
                      "oracle", want, "ref", g)
    print(f"{len(lines)} cases; reference disagrees on {bad}")


if __name__ == "__main__":
    main()
