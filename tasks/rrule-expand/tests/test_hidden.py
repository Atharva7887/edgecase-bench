import json
from pathlib import Path

import pytest

from solution import expand

_HERE = Path(__file__).parent
CASES = json.loads((_HERE / "cases.json").read_text(encoding="utf-8"))


def _id(case):
    return f"{case['dtstart']}|{case['rule']}|{case['max_items']}"


@pytest.mark.parametrize("case", CASES, ids=[_id(c) for c in CASES])
def test_case(case):
    if case["expected"] == "ValueError":
        with pytest.raises(ValueError):
            expand(case["dtstart"], case["rule"], case["max_items"])
    else:
        assert expand(case["dtstart"], case["rule"], case["max_items"]) == case["expected"]


def test_default_max_items():
    out = expand("2025-01-01T00:00:00", "FREQ=DAILY")
    assert len(out) == 1000 and out[-1] == "2027-09-27T00:00:00"


def test_huge_interval_and_count():
    assert expand("2025-06-15T00:00:00", "FREQ=DAILY;INTERVAL=1000000000000") == ["2025-06-15T00:00:00"]
    assert expand("2025-06-15T00:00:00", "FREQ=YEARLY;COUNT=1000000000000", 2) == [
        "2025-06-15T00:00:00", "2026-06-15T00:00:00"]
