# Glob matching for paths

Implement:

```python
def glob_match(pattern: str, path: str) -> bool:
```

Return whether the **whole** `path` matches `pattern`. Matching is case-sensitive and works on
characters (not bytes). Pattern syntax:

| Pattern | Matches |
|---|---|
| `?` | exactly one character that is not `/` |
| `*` | any run of characters (possibly empty) that contains no `/`. Consecutive `*` behave like one `*`, except for the `**` segments below. |
| `**` as a whole segment | A *segment* is a part of the pattern that starts at the pattern start or right after a `/`, and ends at the pattern end or right before a `/`. If a segment is exactly `**` (two stars, nothing else): `**/` matches zero or more whole directories, i.e. the empty string or any string ending in `/` (so `a/**/b` matches `a/b`, `a/x/b`, `a/x/y/b`); a `**` that ends the pattern matches anything at all, including `/` and the empty string (so `src/**` matches `src/`, `src/a`, `src/a/b`, but not `src`; and `**` alone matches every path, including `""`). Anywhere else, `**` is just `*`. |
| `[...]` | one character from the set. `[!...]` negates the set. `a-z` is an inclusive range (by code point). `]` right after `[` or `[!` is a literal member. `-` as the first or last member is literal. A backslash inside the class escapes the next character. A class never matches `/`, even when negated or when `/` is listed. A `[` with no closing `]` is an ordinary character `[`. |
| `\x` | the character `x` literally (for any `x`). A backslash at the very end of the pattern is a literal backslash. |
| any other character | itself |

Examples:

```python
glob_match("**/*.py", "main.py")             is True
glob_match("*.py", "src/main.py")            is False
glob_match("src/**/test_*.py", "src/test_a.py")   is True
glob_match("a**b", "ax/yb")                  is False   # not a whole segment, so it is just "*"
glob_match("[]a]", "]")                      is True
glob_match("[abc", "[abc")                   is True
```

Patterns can be up to 200 characters and paths up to 100,000 characters. Every call must finish
quickly (well under a second), whatever the pattern.
