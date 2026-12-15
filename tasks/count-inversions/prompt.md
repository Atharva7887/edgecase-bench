# Count inversions

Implement:

```cpp
uint64_t count_inversions(const std::vector<int32_t>& a);
```

Return the number of pairs `(i, j)` with `i < j` and `a[i] > a[j]` (strictly greater: equal
values are not an inversion). Values can be any `int32_t`, including `INT32_MIN` and `INT32_MAX`.
Do not modify `a`.

`a` can have up to 5,000,000 elements; the call must take well under two seconds. The test is
compiled with `-O2 -fsanitize=undefined`.

Examples: `{3, 1, 2}` has 2 inversions; `{2, 2, 1}` has 2; `{1, 1, 1}` has 0.
