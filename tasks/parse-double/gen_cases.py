"""Generate tests/cases.txt for parse-double.

Each line is: <category> <input> <expected bits as 16 hex digits>.
Expected values come from Python's float(), which is correctly rounded (round-half-even).
Run: python gen_cases.py  (deterministic; seed fixed)
"""

import math
import random
import struct
from fractions import Fraction
from pathlib import Path

rng = random.Random(20261215)
MAX = 1.7976931348623157e308


def bits(x: float) -> str:
    return struct.pack(">d", x).hex()


def exact_decimal(fr: Fraction) -> str:
    """Exact decimal string of a dyadic rational p / 2^k as '<digits>e<exp>'."""
    p, q = fr.numerator, fr.denominator
    k = q.bit_length() - 1
    assert q == 1 << k
    digits = p * 5**k  # p / 2^k == p * 5^k / 10^k
    return f"{digits}e-{k}" if k else f"{digits}"


def as_fraction(x: float) -> Fraction:
    return Fraction(x)


def random_double(kind: str) -> float:
    if kind == "normal":
        e = rng.randint(-1022, 1023)
        return math.ldexp(1 + rng.random(), e) / 2
    if kind == "subnormal":
        return math.ldexp(rng.randint(1, 2**52 - 1), -1074)
    if kind == "small":
        return rng.uniform(0, 1000)
    raise ValueError(kind)


cases: list[tuple[str, str]] = []


def add(cat: str, s: str):
    cases.append((cat, s))


# 1. Shortest round-trip reprs and other printf formats of random doubles.
for _ in range(1500):
    x = random_double(rng.choice(["normal", "normal", "subnormal", "small"]))
    x = -x if rng.random() < 0.3 else x
    fmt = rng.choice(["repr", ".17e", ".20e", ".25g", ".40g", ".3e"])
    add("roundtrip", repr(x) if fmt == "repr" else format(x, fmt))

# 2. Exact halfway points between adjacent doubles, and the same points nudged up / down.
def halfway_cases(x: float, count_cat: str):
    nxt = math.nextafter(x, math.inf)
    if math.isinf(nxt):
        mid = as_fraction(x) + (as_fraction(x) - as_fraction(math.nextafter(x, 0))) / 2
    else:
        mid = (as_fraction(x) + as_fraction(nxt)) / 2
    d = exact_decimal(mid)
    mant, _, exp = d.partition("e")
    exp = int(exp) if exp else 0
    add(count_cat, d)
    add(count_cat + "+", f"{mant}{'0' * 20}1e{exp - 21}")
    add(count_cat + "-", f"{int(mant) * 10**21 - 1}e{exp - 21}")


for _ in range(350):
    halfway_cases(random_double("normal"), "halfway")
for _ in range(150):
    halfway_cases(random_double("subnormal"), "halfway-sub")
for x in [0.0, 5e-324, 1e-323, 2.2250738585072014e-308, math.nextafter(2.2250738585072014e-308, 0),
          1.0, 2.0, 0.5, 2**53 * 1.0, 1e23, 9007199254740993.0 - 1, MAX, math.nextafter(MAX, 0)]:
    halfway_cases(x, "halfway-edge")

# 3. Long inputs: many digits, leading and trailing zeros, decimal points in odd places.
for _ in range(300):
    x = random_double(rng.choice(["normal", "subnormal", "small"]))
    d = exact_decimal(as_fraction(x))
    mant, _, exp = d.partition("e")
    exp = int(exp) if exp else 0
    mant = mant + "".join(rng.choice("0123456789") for _ in range(rng.randint(0, 40)))
    exp -= len(mant) - len(d.partition("e")[0])
    cut = rng.randint(0, len(mant))
    num = "0" * rng.randint(0, 5) + mant[:cut] + "." + mant[cut:] + "0" * rng.randint(0, 5)
    if num.startswith("."):
        num = "0" + num if rng.random() < 0.5 else num
    # int(mant) * 10^exp written with the point after `cut` digits needs exponent exp + (len(mant) - cut)
    e_out = exp + (len(mant) - cut)
    add("long", f"{num}E+{e_out}" if e_out >= 0 and rng.random() < 0.1 else f"{num}e{e_out}")

for _ in range(20):
    digits = "".join(rng.choice("0123456789") for _ in range(rng.randint(2000, 10000)))
    add("very-long", f"0.{digits}e{rng.randint(-300, 300)}")
    add("very-long", f"{digits}e-{len(digits) + rng.randint(300, 330)}")

# 4. Boundaries: underflow, overflow, signed zero, giant exponents.
tiny = Fraction(1, 2**1075)  # half the smallest subnormal
big = Fraction(2**1024 - 2**970)  # DBL_MAX + half ulp
for frac, cat in [(tiny, "underflow"), (big, "overflow")]:
    d = exact_decimal(frac)
    mant, _, exp = d.partition("e")
    exp = int(exp) if exp else 0
    add(cat, d)
    add(cat, f"{mant}{'0' * 30}1e{exp - 31}")
    add(cat, f"{int(mant) * 10**31 - 1}e{exp - 31}")
    add(cat, "-" + d)
for s in ["1e-400", "-1e-400", "2.4703282292062327e-324", "2.4703282292062328e-324", "-2.4703282292062328e-324",
          "4.9406564584124654e-324", "1e309", "-1e309", "1.7976931348623157e308", "1.7976931348623158e308",
          "1.7976931348623159e308", "1e999999999999999999999", "-1e999999999999999999999",
          "1e-999999999999999999999", "0e999999999999999999999", "-0e-999999999999999999999",
          "0", "-0", "+0", "0.0", "-0.000", ".0", "0.", "-.0e5", "00000", "1e0", "1E+0", "1e-0",
          "123456789012345678901234567890", "0.1", "0.2", "0.3", "1e23", "8.98846567431158e307",
          "9007199254740993", "9007199254740992.5", "2.2250738585072011e-308", "2.2250738585072012e-308",
          ".5", "5.", "+5", "-.5e-3", "1e+5", "000123.4500e2", "0.000000000000000000000000001e27"]:
    add("special", s)

out = [f"{cat} {s} {bits(float(s))}" for cat, s in cases]
Path(__file__).with_name("tests").joinpath("cases.txt").write_text("\n".join(out) + "\n", encoding="ascii", newline="\n")
print(f"wrote {len(out)} cases")
