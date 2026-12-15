# Resolve a JSON Pointer (RFC 6901)

Implement:

```python
def resolve(doc, pointer: str):
```

`doc` is a parsed JSON value: `dict` (with `str` keys), `list`, `str`, `int`, `float`, `bool` or
`None`. Return the value that `pointer` refers to.

- `""` refers to the whole document.
- Otherwise the pointer must start with `/`; it is split on `/` into reference tokens (so
  `"/a//b"` has tokens `"a"`, `""`, `"b"`). In each token, `~1` means `/` and `~0` means `~`; a `~`
  followed by any other character, or at the end of a token, is invalid.
- Apply the tokens in order:
  - On a `dict`: the token is a key (exactly as unescaped, including `""`).
  - On a `list`: the token must be a canonical non-negative decimal index: `"0"`, or ASCII digits
    with no leading zero. `"-"` refers to the (nonexistent) element after the last one.
  - On any other value (string, number, boolean, null): the pointer cannot continue.

Errors, checked as you walk the pointer from left to right:

| Situation | Raise |
|---|---|
| non-empty pointer not starting with `/`, or an invalid `~` escape anywhere in the pointer | `ValueError` |
| key not present in a dict | `KeyError` |
| token on a list that is not a canonical index, is `"-"`, or is out of range | `IndexError` |
| token applied to a value that is not a dict or list | `TypeError` |

The `ValueError` cases are checked for the whole pointer before walking it.

Examples with `doc = {"a/b": [10, {"~x": True}], "": 5}`:

```python
resolve(doc, "/a~1b/1/~0x")   is True
resolve(doc, "/")             == 5
resolve(doc, "/a~1b/01")        # raises IndexError
resolve(doc, "/a~1b/1/~0x/0")   # raises TypeError
```
