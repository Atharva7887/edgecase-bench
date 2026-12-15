# Split an amount of money by weights

Implement:

```python
def allocate(total: int, weights: list[int]) -> list[int]:
```

`total` is an amount in the smallest currency unit (cents) and may be negative or very large
(far beyond 2**64). `weights` are non-negative integers. Return a list of integers, one per weight,
computed with the **largest remainder method**:

1. Let `W = sum(weights)`. Each party's exact quota is `|total| * w_i / W`.
2. Each party first gets `floor(quota_i)`.
3. The cents still unallocated are handed out one each to the parties with the largest
   fractional remainder of their quota. Ties between equal remainders go to the **lower index**.
4. If `total` is negative, compute the allocation for `|total|` and negate every share.

Consequently the result always sums exactly to `total`, every share is within 1 of its exact quota,
and a party with weight 0 always gets 0.

Raise `ValueError` if `weights` is empty, if any weight is negative, or if all weights are 0.

Examples:

```python
allocate(100, [1, 1, 1])    == [34, 33, 33]
allocate(-100, [1, 1, 1])   == [-34, -33, -33]
allocate(5, [0, 3, 0, 1])   == [0, 4, 0, 1]
```

`weights` can have up to 200,000 entries.
