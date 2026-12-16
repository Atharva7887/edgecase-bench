# Canonical JSON

Implement, in Python 3.12 (standard library only):

```python
def canonicalize(text: str) -> str:
```

Parse `text` as strict JSON and return its canonical form, the one used for hashing and signing
JSON (the JSON Canonicalization Scheme, RFC 8785). Two inputs that mean the same JSON data must
give identical output. Raise `ValueError` for any input that is not acceptable as described below.

## Input: what is accepted

The grammar is RFC 8259 JSON, strictly:

* Values: objects, arrays, strings, numbers, `true`, `false`, `null`. Any value may be the top
  level. Insignificant whitespace is only space, tab, LF and CR, and only between tokens.
* Numbers: `-?(0|[1-9][0-9]*)(\.[0-9]+)?([eE][+-]?[0-9]+)?`. No `NaN`, `Infinity`, `+1`, `.5`,
  `1.`, `01`, hex.
* Strings: any character other than `"`, `\` and U+0000..U+001F appears literally; escapes are
  `\" \\ \/ \b \f \n \r \t \uXXXX` (hex digits in either case).
* No trailing commas, comments, or anything after the top-level value.

On top of the grammar (these make the data well-defined as I-JSON, RFC 7493):

* **Unicode.** Every string (keys included) must be valid Unicode after unescaping: a `\uD800`-
  `\uDBFF` escape must be immediately followed by a `\uDC00`-`\uDFFF` escape (the pair is one
  character); any other surrogate escape, and any surrogate code point appearing literally in
  `text`, is an error.
* **Duplicate keys.** An object must not contain the same key twice, comparing keys after
  unescaping (`{"a":1,"a":2}` is a duplicate).
* **Numbers are IEEE-754 doubles.** Every number, integer-looking or not, denotes the double
  nearest to its decimal value (round half to even). A number whose magnitude rounds to infinity
  is an error; one that underflows becomes 0. So `12345678901234567890` denotes
  12345678901234567168, and `1e400` is an error.
* **Depth.** Nesting can be very deep: inputs with 100,000 nested arrays/objects are valid and
  must be handled (no `RecursionError`, no crash). Inputs can be several megabytes; each test
  allows a few seconds.

## Output: the canonical form

* No whitespace at all.
* `true`, `false`, `null` as themselves.
* **Numbers** are written the way ECMAScript's `Number.prototype.toString()` writes the double
  (this is what JavaScript's `JSON.stringify` does). Let the shortest decimal that round-trips to
  the double be `s × 10^(n-k)`, where `s` is the k-digit integer (no trailing zeros) and `n` is the
  position of the decimal point. Then:
  * negative zero is written `0`, and other negative numbers get a leading `-`;
  * if `k <= n <= 21`: the k digits followed by `n-k` zeros (`100`, `12345678901234567000`);
  * if `0 < n <= 21`: the digits with a decimal point after the first `n` (`123.456`);
  * if `-6 < n <= 0`: `0.`, then `-n` zeros, then the digits (`0.000001`);
  * otherwise exponent form: first digit, then `.` and the remaining digits if `k > 1`, then `e`,
    a `+` or `-` sign, and the exponent `n-1` without leading zeros (`1e+21`, `1.5e-7`, `5e-324`).
* **Strings** in double quotes. `"` and `\` are written `\"` and `\\`; U+0008, U+0009, U+000A,
  U+000C, U+000D are written `\b \t \n \f \r`; every other character below U+0020 is written
  `\u00XX` with **lowercase** hex. Every other character, including `/`, U+007F, U+2028 and all
  non-ASCII characters, is written as itself (no `\u` escapes).
* **Arrays** keep their order.
* **Object members** are sorted by key, comparing keys as sequences of **UTF-16 code units**
  (unsigned 16-bit values, lexicographically, a proper prefix sorting first). Note that this is
  not code point order: a character above U+FFFF (stored as a surrogate pair starting with
  0xD800-0xDBFF) sorts *before* a character in U+E000..U+FFFF.

The function returns a Python `str`. (Encoding it as UTF-8 gives the RFC 8785 bytes.)

## Examples

```python
canonicalize('{"b": [1E2, -0, 1e-7], "a": "\\u00e9\\u001F"}')
# '{"a":"é\\u001f","b":[100,0,1e-7]}'

canonicalize('{"\\ue000": 1, "\\ud83d\\ude00": 2}')
# '{"😀":2,"":1}'

canonicalize('[0.1, 9007199254740993, 1e21, 1e20]')
# '[0.1,9007199254740992,1e+21,100000000000000000000]'
```
