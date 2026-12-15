# Repeating decimal to fraction

Implement:

```python
def to_fraction(s: str) -> str:
```

`s` is a decimal number that may have a repeating part written in parentheses. Grammar (no other
characters, no whitespace anywhere):

```
number    := ["-"] digits [ "." [digits] [ "(" digits ")" ] ]
digits    := one or more ASCII characters 0-9
```

with one extra rule: if there is a `.`, at least one digit or a repeating group must follow it
(`"1."` is invalid, `"1.(3)"` is valid). Leading zeros are allowed (`"007.50"`). A `+` sign is not
allowed. Anything that does not match raises `ValueError`.

`"0.1(6)"` means 0.1666..., `"12.34(56)"` means 12.34565656..., `"-0.(142857)"` means -1/7.

Return the exact value as a reduced fraction string `"p/q"` with `q > 1`, or as `"p"` when the value
is an integer. Zero is always `"0"` (never `"-0"`); a negative value has its sign on `p`.

Examples:

```python
to_fraction("0.1(6)")      == "1/6"
to_fraction("0.(9)")       == "1"
to_fraction("-12.5")       == "-25/2"
to_fraction("-0.(0)")      == "0"
to_fraction("3")           == "3"
```

Inputs can be up to 5,000 characters long.
