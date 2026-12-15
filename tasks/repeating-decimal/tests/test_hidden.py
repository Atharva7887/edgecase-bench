import random
from fractions import Fraction

import pytest

from solution import to_fraction


@pytest.mark.parametrize("s,expected", [
    ("0.1(6)", "1/6"), ("0.(9)", "1"), ("-12.5", "-25/2"), ("-0.(0)", "0"), ("3", "3"),
    ("12.34(56)", "61111/4950"), ("-0.(142857)", "-1/7"), ("0", "0"), ("-0", "0"), ("-0.0", "0"),
    ("007.50", "15/2"), ("1.(3)", "4/3"), ("1.(0)", "1"), ("0.(3)", "1/3"), ("9.(9)", "10"),
    ("-9.(9)", "-10"), ("0.00(1)", "1/900"), ("0.5", "1/2"), ("100", "100"), ("0.(09)", "1/11"),
    ("-1.(285714)", "-9/7"), ("0.1(0)", "1/10"), ("000", "0"), ("2.(142857)", "15/7"),
])
def test_examples(s, expected):
    assert to_fraction(s) == expected


@pytest.mark.parametrize("bad", [
    "", "-", "1.", "-1.", ".5", "1.()", "1.(", "1.(3", "1.3)", "+1", " 1", "1 ", "1\n", "\n1",
    "1_000", "1e5", "1.2.3", "1.(3)4", "1.(3)(4)", "--1", "1-", "(3)", "0x10", "١٢", "1.٥", "²",
    "１", "1.(３)", "1,5", "inf", "nan", "1.(-3)", "- 1", "1.\t2",
])
def test_invalid_input_raises(bad):
    with pytest.raises(ValueError):
        to_fraction(bad)


def test_random_round_trip():
    rng = random.Random(77)
    for _ in range(3000):
        q = rng.randint(1, 400)
        p = rng.randint(-5000, 5000)
        value = Fraction(p, q)
        s = _decimal_expansion(value)
        expected = str(value.numerator) if value.denominator == 1 else f"{value.numerator}/{value.denominator}"
        assert to_fraction(s) == expected, s


def _decimal_expansion(value):
    """Exact decimal expansion of a fraction using long division with cycle detection."""
    sign = "-" if value < 0 else ""
    value = abs(value)
    whole, rem = divmod(value.numerator, value.denominator)
    if rem == 0:
        return f"{sign}{whole}"
    digits, seen = [], {}
    while rem and rem not in seen:
        seen[rem] = len(digits)
        rem *= 10
        digits.append(str(rem // value.denominator))
        rem %= value.denominator
    if not rem:
        return f"{sign}{whole}.{''.join(digits)}"
    start = seen[rem]
    return f"{sign}{whole}.{''.join(digits[:start])}({''.join(digits[start:])})"


def test_long_inputs():
    s = "1" + "0" * 2000 + "." + "5" * 1000 + "(" + "3" * 1500 + ")"
    whole = 10**2000
    frac = Fraction(int("5" * 1000), 10**1000)
    rep = Fraction(int("3" * 1500), (10**1500 - 1) * 10**1000)
    v = whole + frac + rep
    assert to_fraction(s) == f"{v.numerator}/{v.denominator}"


def test_result_is_reduced():
    out = to_fraction("0.(714285)")
    assert out == "5/7"
