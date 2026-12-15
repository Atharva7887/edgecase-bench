import re
from fractions import Fraction
from math import gcd

_NUMBER = re.compile(r"(-?)([0-9]+)(?:(\.)([0-9]*)(?:\(([0-9]+)\))?)?")


def to_fraction(s):
    if not isinstance(s, str):
        raise ValueError("expected a string")
    m = _NUMBER.fullmatch(s)
    if not m:
        raise ValueError(f"not a valid number: {s!r}")
    sign, whole, dot, frac, rep = m.groups()
    frac = frac or ""
    if dot and not frac and rep is None:
        raise ValueError(f"no digits after the decimal point: {s!r}")
    value = Fraction(int(whole))
    if frac:
        value += Fraction(int(frac), 10 ** len(frac))
    if rep is not None:
        value += Fraction(int(rep), (10 ** len(rep) - 1) * 10 ** len(frac))
    if sign:
        value = -value
    p, q = value.numerator, value.denominator
    assert gcd(p, q) == 1
    return str(p) if q == 1 else f"{p}/{q}"
