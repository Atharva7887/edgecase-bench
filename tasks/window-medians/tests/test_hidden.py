import random
import time

import pytest

from solution import window_medians


def oracle(nums, k):
    out = []
    for i in range(len(nums) - k + 1):
        w = sorted(nums[i:i + k])
        out.append(w[k // 2] if k % 2 else (w[k // 2 - 1] + w[k // 2]) // 2)
    return out


@pytest.mark.parametrize("nums,k,expected", [
    ([1, 3, -1, -3, 5, 3, 6, 7], 3, [1, -1, -1, 3, 5, 6]),
    ([1, 2, 3, 4], 2, [1, 2, 3]),
    ([-3, 0], 2, [-2]),
    ([5], 1, [5]),
    ([2, 2, 2, 2], 2, [2, 2, 2]),
    ([-1, -2], 2, [-2]),
    ([-1, -1], 2, [-1]),
    ([1, 2], 2, [1]),
    ([7, 1, 7, 1, 7], 5, [7]),
    ([10**18, 10**18 - 1], 2, [10**18 - 1]),
    ([-10**18, -10**18 + 1], 2, [-10**18]),
    ([10**18, -10**18, 3], 2, [0, -10**18 // 2 + 1]),
])
def test_examples(nums, k, expected):
    assert window_medians(nums, k) == expected


@pytest.mark.parametrize("nums,k", [([1, 2], 0), ([1, 2], 3), ([], 1), ([1], -1)])
def test_invalid_k(nums, k):
    with pytest.raises(ValueError):
        window_medians(nums, k)


def test_big_values_exact():
    nums = [10**18 - 1, 10**18 - 4, 10**18 - 3, 10**18]
    assert window_medians(nums, 2) == oracle(nums, 2) == [10**18 - 3, 10**18 - 4, 10**18 - 2]


def test_random_small_against_oracle():
    rng = random.Random(8)
    for _ in range(3000):
        n = rng.randint(1, 30)
        pool = rng.choice([[0, 1, 2], list(range(-5, 6)), [-10**18, 10**18, 0, 7, -7]])
        nums = [rng.choice(pool) if rng.random() < 0.7 else rng.randint(-10**18, 10**18) for _ in range(n)]
        k = rng.randint(1, n)
        assert window_medians(nums, k) == oracle(nums, k), (nums, k)


def test_many_duplicates_large():
    rng = random.Random(9)
    nums = [rng.randint(0, 3) for _ in range(50_000)]
    got = window_medians(nums, 1000)
    assert len(got) == 49_001
    # spot-check against the oracle
    for i in range(0, 49_001, 4_999):
        w = sorted(nums[i:i + 1000])
        assert got[i] == (w[499] + w[500]) // 2


@pytest.mark.parametrize("k", [1, 2, 3, 1001, 100_000, 199_999, 200_000])
def test_large_inputs_fast(k):
    rng = random.Random(k)
    nums = [rng.randint(-10**18, 10**18) for _ in range(200_000)]
    start = time.perf_counter()
    got = window_medians(nums, k)
    elapsed = time.perf_counter() - start
    assert len(got) == 200_000 - k + 1
    for i in (0, len(got) // 2, len(got) - 1):
        w = sorted(nums[i:i + k])
        assert got[i] == (w[k // 2] if k % 2 else (w[k // 2 - 1] + w[k // 2]) // 2)
    assert elapsed < 6.0
