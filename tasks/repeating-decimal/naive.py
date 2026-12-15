import re
from fractions import Fraction

_NUMBER = re.compile(r"^(-?)(\d+)(?:\.(\d*)(?:\((\d+)\))?)?$")


def to_fraction(s):
    m = _NUMBER.match(s)
    if not m:
        raise ValueError(s)
    sign, whole, frac, rep = m.groups()
    frac = frac or ""
    value = Fraction(int(whole))
    if frac:
        value += Fraction(int(frac), 10 ** len(frac))
    if rep:
        value += Fraction(int(rep), (10 ** len(rep) - 1) * 10 ** len(frac))
    out = str(value)
    return ("-" + out) if sign else out
