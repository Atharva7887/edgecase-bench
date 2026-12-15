# Sliding-window medians

Implement:

```python
def window_medians(nums: list[int], k: int) -> list[int]:
```

For every window of `k` consecutive elements of `nums` (there are `len(nums) - k + 1` of them,
in order), return its median as an **int**:

- if `k` is odd, the middle element of the sorted window;
- if `k` is even, `floor((a + b) / 2)` where `a` and `b` are the two middle elements of the sorted
  window, with floor rounding toward negative infinity (so the median of `[-3, 0]` is `-2`).

Values are integers in the range `[-10**18, 10**18]` and may repeat.
Raise `ValueError` if `k < 1` or `k > len(nums)`.

Examples:

```python
window_medians([1, 3, -1, -3, 5, 3, 6, 7], 3) == [1, -1, -1, 3, 5, 6]
window_medians([1, 2, 3, 4], 2)               == [1, 2, 3]
window_medians([-3, 0], 2)                    == [-2]
```

`nums` can have up to 200,000 elements and `k` can be anything up to `len(nums)`; it must run in
a few seconds.
