# Parse a decimal string to the nearest double

Implement:

```cpp
double parse_double(const std::string& s);
```

Grammar (the whole string must match; no whitespace):

```
[+|-] ( digits [ "." [digits] ] | "." digits ) [ ("e"|"E") [+|-] digits ]
```

where `digits` is one or more ASCII `0`-`9`. Anything else (including `inf`, `nan`, hex floats,
`_`, an empty exponent) must throw `std::invalid_argument`.

Return the IEEE-754 binary64 value **nearest** to the exact decimal value, with ties rounded to
the value whose last mantissa bit is 0 (round-half-to-even). This must hold for every input:

- any number of significant digits (inputs can have 10,000 digits) and leading/trailing zeros;
- subnormal results, and underflow to zero (a value at or below half of the smallest subnormal,
  i.e. at or below 2^-1075, rounds to zero; exactly 2^-1075 rounds to zero by the tie rule);
- overflow to infinity (a value at or above DBL_MAX + half an ulp, i.e. 2^1024 - 2^970, becomes
  infinity);
- exponents of any size (`1e999999999999999999999` is infinity, `0e999999999999999999999` is 0);
- the sign is kept, including for zero (`-0`, `-1e-400` give -0.0) and infinity.

You may **not** use the standard library's text-to-number parsers. The test file poisons these
identifiers with `#pragma GCC poison` after including the standard headers, so any use is a
compile error: `strtod strtof strtold atof atoi atol stod stof stold from_chars sscanf scanf fscanf
istringstream stringstream istream cin`. Everything else (including `<cmath>`, `long double`,
`unsigned __int128`) is allowed.

About 3,500 conversions, some with hundreds of digits, must finish within a few seconds when
compiled with `-O2 -fsanitize=undefined`.
