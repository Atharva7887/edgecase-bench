# Sort versions by Semantic Versioning 2.0.0 precedence

Implement:

```python
def sort_versions(versions: list[str]) -> list[str]:
```

Return a new list with the versions sorted in **ascending precedence** as defined by
Semantic Versioning 2.0.0 (semver.org). Do not modify the input list.

Validity (raise `ValueError` if *any* input string is not a valid version):

- A version is `MAJOR.MINOR.PATCH`, optionally followed by `-PRERELEASE`, optionally followed
  by `+BUILD`.
- `MAJOR`, `MINOR`, `PATCH` are non-negative decimal integers with no leading zeros
  (`0` is fine, `01` is not).
- `PRERELEASE` and `BUILD` are non-empty series of dot-separated identifiers. Each identifier
  is non-empty and uses only ASCII `[0-9A-Za-z-]`.
- A pre-release identifier made only of digits is *numeric* and must not have leading zeros.
  Build identifiers may have leading zeros.
- No other characters (including whitespace) are allowed anywhere.

Precedence:

- Compare `MAJOR`, `MINOR`, `PATCH` numerically, in that order.
- When those are equal, a version **with** a pre-release has lower precedence than the same
  version without one.
- Two pre-releases are compared identifier by identifier, left to right:
  numeric identifiers compare numerically; alphanumeric identifiers compare lexically in ASCII
  order; a numeric identifier always has lower precedence than an alphanumeric one; if all
  shared identifiers are equal, the version with fewer identifiers has lower precedence.
- Build metadata is ignored for precedence.
- Versions of equal precedence keep their relative order from the input (stable sort).

Example: `1.0.0-alpha < 1.0.0-alpha.1 < 1.0.0-alpha.beta < 1.0.0-beta < 1.0.0-beta.2 <
1.0.0-beta.11 < 1.0.0-rc.1 < 1.0.0`.

Inputs may contain up to 100,000 versions.
