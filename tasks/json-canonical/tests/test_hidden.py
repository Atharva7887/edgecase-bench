import json
import random
import time
from pathlib import Path

import pytest

from solution import canonicalize

_HERE = Path(__file__).parent
CASES = json.loads((_HERE / "cases.json").read_text(encoding="utf-8"))
VALID = [c for c in CASES if c["expected"] != "ValueError"]
INVALID = [c for c in CASES if c["expected"] == "ValueError"]


@pytest.mark.parametrize("case", VALID, ids=[ascii(c["input"])[:60] for c in VALID])
def test_valid(case):
    assert canonicalize(case["input"]) == case["expected"]


@pytest.mark.parametrize("case", INVALID, ids=[ascii(c["input"])[:60] for c in INVALID])
def test_invalid(case):
    with pytest.raises(ValueError):
        canonicalize(case["input"])


def test_deep_arrays():
    n = 100_000
    assert canonicalize("[" * n + "]" * n) == "[" * n + "]" * n


def test_deep_mixed():
    n = 50_000
    text = '{"a":[' * n + "-0" + "]}" * n
    assert canonicalize(text) == '{"a":[' * n + "0" + "]}" * n


def test_deep_unbalanced_is_error():
    n = 100_000
    with pytest.raises(ValueError):
        canonicalize("[" * n + "]" * (n - 1))


def test_large_document_speed():
    rng = random.Random(7)
    items = [{"id": i, "name": f"itemé{i}", "v": rng.random() * 10 ** rng.randint(-8, 25),
              "tags": ["x", "y ", "\U0001F600"]} for i in range(30_000)]
    text = json.dumps(items, ensure_ascii=True)
    t0 = time.perf_counter()
    out = canonicalize(text)
    assert time.perf_counter() - t0 < 20
    assert out.startswith('[{"id":0,"name":"itemé0","tags":["x","y ","\U0001F600"],"v":')
