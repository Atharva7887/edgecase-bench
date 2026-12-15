# Parse a 64-bit integer

Implement:

```cpp
bool parse_int64(const std::string& s, int base, int64_t& out);
```

Parse the **whole** string `s` as an integer written in `base` (2 to 36):

- optional sign `+` or `-`, then one or more digits, and nothing else (no whitespace, no `0x`/`0b`
  prefixes, no separators);
- digits are `0`-`9` then letters `a`-`z` (case-insensitive) for values 10-35; every digit must be
  less than `base`;
- any number of leading zeros is allowed; `-0` is `0`.

If `s` is valid and its value fits in `int64_t` (from -9223372036854775808 to
9223372036854775807), store it in `out` and return `true`. Otherwise (invalid syntax, value out of
range, or `base` outside 2..36) return `false` and **leave `out` unchanged**.

The test is compiled with `-fsanitize=undefined`: signed overflow anywhere, even in a value you
later discard, counts as a failure.

Examples:

```cpp
parse_int64("-9223372036854775808", 10, x)  // true, x == INT64_MIN
parse_int64("9223372036854775808", 10, x)   // false
parse_int64("7fffffffffffffff", 16, x)      // true
parse_int64("0x10", 16, x)                  // false
parse_int64(" 1", 10, x)                    // false
```
