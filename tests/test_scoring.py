from math import comb

import pytest

from edgecase_bench.scoring import model_score, pass_at_k, summarize


@pytest.mark.parametrize("n,c,k", [(5, 0, 1), (5, 1, 1), (5, 2, 3), (10, 3, 5), (3, 3, 3), (4, 1, 4)])
def test_pass_at_k_matches_definition(n, c, k):
    expected = 1 - comb(n - c, k) / comb(n, k)
    assert pass_at_k(n, c, k) == pytest.approx(expected)


def test_pass_at_1_is_fraction():
    assert pass_at_k(4, 1, 1) == 0.25


def test_pass_at_k_edges():
    assert pass_at_k(3, 0, 3) == 0.0
    assert pass_at_k(3, 1, 3) == 1.0
    with pytest.raises(ValueError):
        pass_at_k(3, 1, 4)
    with pytest.raises(ValueError):
        pass_at_k(3, 4, 1)


def test_summarize_and_model_score():
    recs = [
        {"model": "m", "task": "t1", "outcome": "pass", "passed": 5, "total": 5},
        {"model": "m", "task": "t1", "outcome": "fail", "passed": 3, "total": 5},
        {"model": "m", "task": "t2", "outcome": "timeout", "passed": 0, "total": 0},
        {"model": "m", "task": "t2", "outcome": "fail", "passed": 1, "total": 4},
    ]
    table = summarize(recs)
    cell = table["m"]["t1"]
    assert (cell.n, cell.c) == (2, 1)
    assert cell.mean_test_fraction == pytest.approx(0.8)
    assert table["m"]["t2"].outcomes["timeout"] == 1
    assert model_score(table["m"], 1) == pytest.approx(0.25)
    assert model_score(table["m"], 2) == pytest.approx(0.5)
    assert model_score(table["m"], 3) is None
