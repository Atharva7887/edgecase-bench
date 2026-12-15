import random
from fractions import Fraction
from math import floor

import pytest

from solution import allocate


def oracle(total, weights):
    """Straight from the spec, with exact rationals."""
    sign = -1 if total < 0 else 1
    t = abs(total)
    w_sum = sum(weights)
    quotas = [Fraction(t * w, w_sum) for w in weights]
    shares = [floor(q) for q in quotas]
    left = t - sum(shares)
    order = sorted(range(len(weights)), key=lambda i: (-(quotas[i] - shares[i]), i))
    for i in order[:left]:
        shares[i] += 1
    return [sign * s for s in shares]


@pytest.mark.parametrize("total,weights,expected", [
    (100, [1, 1, 1], [34, 33, 33]),
    (-100, [1, 1, 1], [-34, -33, -33]),
    (5, [0, 3, 0, 1], [0, 4, 0, 1]),
    (0, [1, 2, 3], [0, 0, 0]),
    (1, [1, 1], [1, 0]),
    (2, [1, 1, 1], [1, 1, 0]),
    (10, [3], [10]),
    (-1, [5, 5], [-1, 0]),
    (7, [2, 3, 2], [2, 3, 2]),
    (1, [0, 0, 7], [0, 0, 1]),
])
def test_examples(total, weights, expected):
    assert allocate(total, weights) == expected


def test_tie_break_goes_to_lower_index():
    # remainders: all three parties have remainder 1/3; two leftover cents go to indexes 0 and 1
    assert allocate(5, [1, 1, 1]) == [2, 2, 1]
    # equal remainders but the later party has the larger weight: still lower index first
    assert allocate(3, [1, 3, 1, 3]) == oracle(3, [1, 3, 1, 3])


def test_huge_totals_are_exact():
    total = 10**20 + 1
    assert allocate(total, [1, 1, 1]) == [33333333333333333334, 33333333333333333334, 33333333333333333333]
    total = 2**80 + 12345
    weights = [3, 7, 11, 13]
    res = allocate(total, weights)
    assert sum(res) == total and res == oracle(total, weights)


def test_huge_weights():
    weights = [10**30, 1, 10**30 + 7]
    assert allocate(10**6 + 3, weights) == oracle(10**6 + 3, weights)


def test_negative_total_is_mirror_of_positive():
    for total, weights in [(-7, [1, 2]), (-10**19 - 1, [1, 1, 1]), (-5, [2, 0, 3])]:
        assert allocate(total, weights) == [-x for x in allocate(-total, weights)]


@pytest.mark.parametrize("weights", [[], [1, -1], [0, 0], [0]])
def test_invalid_weights(weights):
    with pytest.raises(ValueError):
        allocate(10, weights)


def test_does_not_mutate_weights():
    w = [3, 1, 2]
    allocate(17, w)
    assert w == [3, 1, 2]


def test_random_against_oracle():
    rng = random.Random(42)
    for _ in range(2000):
        n = rng.randint(1, 8)
        weights = [rng.choice([0, 1, 2, 3, rng.randint(0, 10**9)]) for _ in range(n)]
        if sum(weights) == 0:
            weights[rng.randrange(n)] = 1
        total = rng.choice([rng.randint(-1000, 1000), rng.randint(-10**25, 10**25)])
        res = allocate(total, weights)
        assert res == oracle(total, weights)
        assert sum(res) == total


def test_many_parties_fast():
    rng = random.Random(3)
    weights = [rng.randint(0, 1000) for _ in range(200_000)]
    total = 10**15 + 987_654_321
    res = allocate(total, weights)
    assert sum(res) == total
    assert all(r == 0 for r, w in zip(res, weights) if w == 0)
    assert res == oracle(total, weights)
