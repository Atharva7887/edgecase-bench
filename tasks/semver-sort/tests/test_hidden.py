import functools
import random
import re

import pytest

from solution import sort_versions

SPEC_ORDER = ["1.0.0-alpha", "1.0.0-alpha.1", "1.0.0-alpha.beta", "1.0.0-beta", "1.0.0-beta.2",
              "1.0.0-beta.11", "1.0.0-rc.1", "1.0.0"]


# --- independent oracle: a comparator written straight from the spec text -----------------
def _split(v):
    v = v.split("+", 1)[0]
    if "-" in v:
        core, pre = v.split("-", 1)
        pre = pre.split(".")
    else:
        core, pre = v, None
    return [int(x) for x in core.split(".")], pre


def _cmp_ident(a, b):
    an, bn = a.isdigit(), b.isdigit()
    if an and bn:
        return (int(a) > int(b)) - (int(a) < int(b))
    if an != bn:
        return -1 if an else 1
    return (a > b) - (a < b)


def _cmp(x, y):
    cx, px = _split(x)
    cy, py = _split(y)
    if cx != cy:
        return -1 if cx < cy else 1
    if px is None or py is None:
        return 0 if px is py else (1 if px is None else -1)
    for a, b in zip(px, py):
        c = _cmp_ident(a, b)
        if c:
            return c
    return (len(px) > len(py)) - (len(px) < len(py))


def oracle(vs):
    return sorted(vs, key=functools.cmp_to_key(_cmp))


def test_spec_example_order():
    shuffled = SPEC_ORDER[:]
    random.Random(1).shuffle(shuffled)
    assert sort_versions(shuffled) == SPEC_ORDER


def test_does_not_mutate_input():
    data = ["2.0.0", "1.0.0"]
    sort_versions(data)
    assert data == ["2.0.0", "1.0.0"]


def test_numeric_core_comparison():
    assert sort_versions(["1.10.0", "1.9.0", "1.2.10", "1.2.9", "10.0.0", "9.0.0"]) == [
        "1.2.9", "1.2.10", "1.9.0", "1.10.0", "9.0.0", "10.0.0"]


def test_numeric_prerelease_identifiers_compare_numerically():
    assert sort_versions(["1.0.0-11", "1.0.0-2", "1.0.0-1"]) == ["1.0.0-1", "1.0.0-2", "1.0.0-11"]


def test_numeric_below_alphanumeric():
    assert sort_versions(["1.0.0-a", "1.0.0-999", "1.0.0-0a"]) == ["1.0.0-999", "1.0.0-0a", "1.0.0-a"]


def test_alphanumeric_ascii_order():
    # ASCII: '-' < digits < uppercase < lowercase
    assert sort_versions(["1.0.0-b", "1.0.0-B", "1.0.0-a-", "1.0.0-a", "1.0.0--"]) == [
        "1.0.0--", "1.0.0-B", "1.0.0-a", "1.0.0-a-", "1.0.0-b"]


def test_shorter_prefix_is_lower():
    assert sort_versions(["1.0.0-a.b.c", "1.0.0-a.b", "1.0.0-a"]) == ["1.0.0-a", "1.0.0-a.b", "1.0.0-a.b.c"]


def test_build_metadata_ignored_and_sort_is_stable():
    data = ["1.0.0+zzz", "1.0.0+aaa", "1.0.0-rc.1+b", "1.0.0", "1.0.0-rc.1+a", "1.0.0+001"]
    assert sort_versions(data) == ["1.0.0-rc.1+b", "1.0.0-rc.1+a", "1.0.0+zzz", "1.0.0+aaa", "1.0.0", "1.0.0+001"]


def test_hyphens_inside_prerelease():
    assert sort_versions(["1.0.0-x-y-z.--", "1.0.0-x-y-z.-"]) == ["1.0.0-x-y-z.-", "1.0.0-x-y-z.--"]


def test_empty_list():
    assert sort_versions([]) == []


@pytest.mark.parametrize("bad", [
    "1", "1.0", "1.0.0.0", "01.0.0", "1.01.0", "1.0.01", "1.0.0-01", "1.0.0-alpha.01",
    "1.0.0-", "1.0.0+", "1.0.0-a..b", "1.0.0+a..b", "1.0.0-a.", "1.0.0-.a", "1.0.0 ",
    " 1.0.0", "v1.0.0", "1.0.0-a_b", "1.0.0-é", "1.0.0+é", "-1.0.0", "1.0.0-+b", "1..0.0",
    "１.0.0", "1.0.0\n", "1.0.0-a+b+c", "",
])
def test_invalid_versions_raise(bad):
    with pytest.raises(ValueError):
        sort_versions(["1.0.0", bad])


@pytest.mark.parametrize("good", ["0.0.0", "1.0.0-0", "1.0.0-0a", "1.0.0-a0", "1.0.0+01.002",
                                  "1.0.0-0.0.0", "999999999999999999999.0.0", "1.0.0--a", "1.0.0-a+-"])
def test_valid_edge_versions_accepted(good):
    assert sort_versions([good]) == [good]


def _random_version(rng):
    def num():
        return str(rng.choice([0, 1, 2, 9, 10, 11, rng.randint(0, 10**6)]))

    def ident():
        if rng.random() < 0.5:
            return num()
        return "".join(rng.choice("0123456789abAB-z") for _ in range(rng.randint(1, 4)))

    v = f"{rng.choice(['0', '1', '2'])}.{rng.choice(['0', '1', '10'])}.{rng.choice(['0', '2', '11'])}"
    if rng.random() < 0.7:
        v += "-" + ".".join(ident() for _ in range(rng.randint(1, 3)))
    if rng.random() < 0.3:
        v += "+" + ".".join(rng.choice(["001", "b", "x-y"]) for _ in range(rng.randint(1, 2)))
    return v


def test_random_against_oracle():
    rng = random.Random(20261215)
    for _ in range(300):
        data = [_random_version(rng) for _ in range(rng.randint(1, 40))]
        # drop anything that the oracle generator made invalid (leading-zero numeric identifiers)
        data = [v for v in data if not re.search(r"(^|[.-])0\d", v.split("+")[0])]
        assert sort_versions(data) == oracle(data)


def test_large_input_is_fast():
    rng = random.Random(7)
    data = [_random_version(rng) for _ in range(100_000)]
    data = [v for v in data if not re.search(r"(^|[.-])0\d", v.split("+")[0])]
    assert sort_versions(data) == oracle(data)
