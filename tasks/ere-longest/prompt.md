# POSIX extended regex search, leftmost-longest

Implement in C++17 (single file, standard library only):

```cpp
#include <string>
#include <utility>
#include <stdexcept>

// Returns {start, end} (byte offsets, end exclusive) of the leftmost-longest match of `pattern`
// in `text`, or {-1, -1} if there is none. Throws std::invalid_argument for an invalid pattern.
std::pair<long, long> ere_search(const std::string& pattern, const std::string& text);
```

`<regex>`, `regcomp`/`regexec` and similar are not available (the test file poisons them).
Pattern and text are arbitrary bytes (no character set, no locale: byte values 0-255, compared
as unsigned).

## Match semantics

A *match* is a pair `(s, e)`, `0 <= s <= e <= text.size()`, such that the whole pattern matches
exactly the bytes `text[s..e)`. Among all matches, return the one with the **smallest `s`**, and
among those the **largest `e`** (POSIX "leftmost-longest"; this is *not* the leftmost-first rule of
Perl/PCRE/ECMAScript: `a|ab` on `"abc"` gives `{0, 2}`). Empty matches count (`x*` on `"abc"`
gives `{0, 0}`; the empty pattern matches `{0, 0}`).

## Syntax

* **Ordinary bytes.** Any byte other than `\ . [ ( ) * + ? { | ^ $` matches itself. `]` and `}`
  are ordinary outside brackets.
* **`\` + any byte** matches that byte literally (`\.` is a dot, `\a` is `a`, `\\` is a backslash,
  `\n` is the letter `n`). A `\` at the end of the pattern is invalid.
* **`.`** matches any byte, including `\n` and `\0`.
* **`^`** and **`$`** are assertions that may appear anywhere: `^` holds only at offset 0 of the
  text, `$` only at offset `text.size()` (there is no multiline mode). `a^b` can never match.
* **Groups** `( ... )`; `()` matches the empty string. A `(` without a matching `)`, or a `)`
  without a matching `(`, is invalid.
* **Alternation** `|` has the lowest precedence; branches may be empty (`a|` matches `a` or the
  empty string).
* **Repetition** follows an atom (a byte, `.`, bracket expression, escape or group):
  `*` (0 or more), `+` (1 or more), `?` (0 or 1), `{m}`, `{m,}`, `{m,n}` where `m` and `n` are
  1 to 3 decimal digits with value at most 255 and `m <= n` (no spaces, no sign; `{,n}` is
  invalid). Repetition operators can follow each other and then apply to everything before
  them: `a**` is `(a*)*`, `a{2}{3}` is `(a{2}){3}`, and **`a+?` is `(a+)?`, not a lazy
  quantifier** (there is no laziness anywhere: only leftmost-longest). A repetition operator with
  nothing to repeat (at the start of the pattern or of a group or branch) is invalid, and so is
  one directly after `^` or `$`. A `{` that does not start a valid bound is invalid.
* **Bracket expressions** `[...]` match one byte from a set; `[^...]` matches one byte *not* in
  it (including `\n`). Inside the brackets:
  * a `]` right after `[` or `[^` is a literal member; any other `]` ends the expression; a
    missing `]` is invalid (so `[]` and `[^]` alone are invalid);
  * **`\` has no special meaning** (POSIX): `[a\]` is the set {`a`, `\`};
  * members are read left to right. If a byte `x` is followed by `-` and then by a byte `y`
    other than `]`, the three bytes form the inclusive range of byte values `x..y` (`y < x` is
    invalid; `x` or `y` may itself be `-`, so `[--/]` is `-` through `/`). Any other `-` is a
    literal member (`[-a]`, `[a-]`). Directly after a range, a `-` may only be the last member:
    `[a-c-]` is fine, `[a-c-e]` is invalid;
  * `[:name:]` adds a character class, for `name` one of `alpha digit alnum upper lower space
    xdigit punct` (ASCII only; `space` is space, `\t \n \v \f \r`; `punct` is printable ASCII
    33-126 that is not a letter or digit). The name runs from `[:` to the next `:]`; any other
    name, or a missing `:]`, is invalid. A class cannot be a range endpoint (`[a-[:digit:]]`
    and `[[:alpha:]-z]` are invalid);
  * a `[` that does not start `[:` is an ordinary member; every other byte is literal.

## Performance

Texts in the tests go up to 200,000 bytes and patterns up to a few hundred bytes (with bounds,
up to a few thousand states). The whole test run has a time limit; inputs such as `(a|aa)*b`
against 200,000 `a`s, or a pattern that only matches at the very end of a long text, must each
finish in well under a second. Exponential backtracking, and running a separate scan from every
start position, are both far too slow.

## Examples

```cpp
ere_search("(a|ab)(c|bcd)", "abcd")   // {0, 4}
ere_search("x*|y+", "yyy")            // {0, 3}
ere_search("[]a]+", "b]a]")           // {1, 4}
ere_search("a{2}{2}", "aaaaa")        // {0, 4}
ere_search("a$", "aba")               // {2, 3}
ere_search("b", "aaa")                // {-1, -1}
ere_search("a{2,1}", "aa")            // throws std::invalid_argument
```
