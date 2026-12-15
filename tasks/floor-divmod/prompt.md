# Floor division and modulo

Implement:

```cpp
bool floor_divmod(int64_t a, int64_t b, int64_t& q, int64_t& r);
```

Compute the floor quotient and the matching remainder:

- `q = floor(a / b)` (rounded toward negative infinity, using exact real division);
- `r = a - q * b` (mathematically), which therefore has the same sign as `b` (or is 0) and
  `|r| < |b|`.

Return `true` and set `q` and `r` when `q` is representable as `int64_t`. Return `false` and leave
`q` and `r` unchanged when `b == 0` or when the quotient does not fit in `int64_t`.

The test is compiled with `-fsanitize=undefined`: any signed overflow during the computation is a
failure, even in an intermediate value.

Examples:

```cpp
floor_divmod(7, 2, q, r)    // true, q = 3,  r = 1
floor_divmod(-7, 2, q, r)   // true, q = -4, r = 1
floor_divmod(7, -2, q, r)   // true, q = -4, r = -1
floor_divmod(-7, -2, q, r)  // true, q = 3,  r = -1
floor_divmod(5, 0, q, r)    // false
```
