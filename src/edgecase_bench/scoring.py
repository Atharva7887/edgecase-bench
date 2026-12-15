"""Scoring: pass@k and per-model / per-task summaries."""

from __future__ import annotations

from collections import Counter, defaultdict
from dataclasses import dataclass, field
from math import comb


def pass_at_k(n: int, c: int, k: int) -> float:
    """Unbiased pass@k estimator (Chen et al., 2021): 1 - C(n-c, k) / C(n, k).

    n samples were drawn, c of them passed. Requires 1 <= k <= n.
    """
    if not 1 <= k <= n:
        raise ValueError(f"need 1 <= k <= n, got k={k}, n={n}")
    if not 0 <= c <= n:
        raise ValueError(f"need 0 <= c <= n, got c={c}, n={n}")
    if n - c < k:
        return 1.0
    return 1.0 - comb(n - c, k) / comb(n, k)


@dataclass
class Cell:
    """All samples of one model on one task."""

    n: int = 0
    c: int = 0
    test_fraction_sum: float = 0.0
    outcomes: Counter = field(default_factory=Counter)

    def add(self, record: dict) -> None:
        self.n += 1
        self.c += record["outcome"] == "pass"
        total = record.get("total") or 0
        self.test_fraction_sum += (record.get("passed", 0) / total) if total else 0.0
        self.outcomes[record["outcome"]] += 1

    @property
    def pass1(self) -> float:
        return self.c / self.n if self.n else 0.0

    @property
    def mean_test_fraction(self) -> float:
        return self.test_fraction_sum / self.n if self.n else 0.0

    def pass_k(self, k: int) -> float | None:
        return pass_at_k(self.n, self.c, k) if self.n >= k else None


def summarize(records: list[dict]) -> dict:
    """Group records into {model: {task: Cell}}."""
    table: dict[str, dict[str, Cell]] = defaultdict(lambda: defaultdict(Cell))
    for r in records:
        table[r["model"]][r["task"]].add(r)
    return {m: dict(t) for m, t in table.items()}


def model_score(cells: dict[str, Cell], k: int = 1) -> float | None:
    """Mean pass@k over the tasks a model attempted (None if some task has fewer than k samples)."""
    vals = [cell.pass_k(k) for cell in cells.values()]
    if not vals or any(v is None for v in vals):
        return None
    return sum(vals) / len(vals)
