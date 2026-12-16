# Results

17 tasks, 3 models, up to 3 samples per task. A sample passes only if it passes **every** hidden test.

| Model | pass@1 | pass@3 | tasks never solved | mean share of tests passed |
|---|---|---|---|---|
| claude-opus-5-5 | 98% | 100% | 0/17 | 100% |
| claude-sonnet-5-5 | 96% | 100% | 0/17 | 100% |
| claude-haiku-5-5 | 94% | 100% | 0/17 | 96% |

## Per task (samples passed / samples run)

| Task | Lang | claude-opus-5-5 | claude-sonnet-5-5 | claude-haiku-5-5 |
|---|---|---|---|---|
| [allocate-cents](../tasks/allocate-cents/prompt.md) | python | 3/3 | 3/3 | 3/3 |
| [build-order](../tasks/build-order/prompt.md) | python | 3/3 | 3/3 | 3/3 |
| [count-inversions](../tasks/count-inversions/prompt.md) | cpp | 3/3 | 3/3 | 3/3 |
| [csv-parse](../tasks/csv-parse/prompt.md) | python | 3/3 | 3/3 | 3/3 |
| [ere-longest](../tasks/ere-longest/prompt.md) | cpp | 3/3 | 3/3 | 3/3 |
| [floor-divmod](../tasks/floor-divmod/prompt.md) | cpp | 3/3 | 3/3 | 3/3 |
| [glob-match](../tasks/glob-match/prompt.md) | python | 2/3 | 2/3 | 2/3 |
| [is-prime-u64](../tasks/is-prime-u64/prompt.md) | cpp | 3/3 | 3/3 | 3/3 |
| [json-canonical](../tasks/json-canonical/prompt.md) | python | 3/3 | 3/3 | 2/3 |
| [json-pointer](../tasks/json-pointer/prompt.md) | python | 3/3 | 3/3 | 3/3 |
| [parse-double](../tasks/parse-double/prompt.md) | cpp | 3/3 | 3/3 | 3/3 |
| [parse-int64](../tasks/parse-int64/prompt.md) | cpp | 3/3 | 3/3 | 3/3 |
| [repeating-decimal](../tasks/repeating-decimal/prompt.md) | python | 3/3 | 2/3 | 3/3 |
| [rrule-expand](../tasks/rrule-expand/prompt.md) | python | 3/3 | 3/3 | 3/3 |
| [semver-sort](../tasks/semver-sort/prompt.md) | python | 3/3 | 3/3 | 2/3 |
| [utf8-validate](../tasks/utf8-validate/prompt.md) | cpp | 3/3 | 3/3 | 3/3 |
| [window-medians](../tasks/window-medians/prompt.md) | python | 3/3 | 3/3 | 3/3 |

## What went wrong

### allocate-cents

The obvious solution multiplies by a float ratio and rounds. That breaks three ways: the parts stop summing to the total, floats lose precision above 2**53 (the tests use totals around 10**20), and rounding a negative total with the 'positive' algorithm shifts the leftover cents to the wrong parties. The spec also pins down the tie-break for equal remainders (lowest index first), which a sort that is not keyed on the index gets wrong, and requires that zero-weight parties never receive a cent.

- **claude-opus-5-5**: 3 pass
- **claude-sonnet-5-5**: 3 pass
- **claude-haiku-5-5**: 3 pass

### build-order

Two traps. First, 'lexicographically smallest topological order' needs a priority queue in Kahn's algorithm; a DFS-based topological sort or a plain FIFO queue returns a valid but wrong order. Second, when there is a cycle the spec asks for the nodes that lie *on* a cycle. The natural shortcut (report whatever Kahn's algorithm could not schedule) also includes every node that merely depends on a cycle. Getting it right needs strongly connected components, done iteratively because the tests include a dependency chain 100,000 nodes long that overflows Python's recursion limit.

- **claude-opus-5-5**: 3 pass
- **claude-sonnet-5-5**: 3 pass
- **claude-haiku-5-5**: 3 pass

### count-inversions

The merge-sort algorithm is well known, so the traps are in the details: the count reaches about 1.25e13 for 5 million elements, so an int counter overflows (undefined behaviour, caught by the sanitizer); equal elements must not be counted (the merge must take from the left half on ties); values include INT32_MIN and INT32_MAX, which break comparisons written as a[i] - a[j] > 0; and the input must not be modified even though it arrives as a const reference. O(n^2) is far too slow.

- **claude-opus-5-5**: 3 pass
- **claude-sonnet-5-5**: 3 pass
- **claude-haiku-5-5**: 3 pass

### csv-parse

Reaching for the csv module or splitting on newlines both fail. Splitting on lines breaks quoted fields that contain newlines. The csv module turns an empty line into [] instead of [''], silently accepts garbage after a closing quote ('"a"b'), does not report an unterminated quote at the end of input, and treats a lone carriage return as a line break. The spec also fixes how a trailing line terminator behaves ('a\n\n' is two records, the second being ['']), which is easy to get wrong by one.

- **claude-opus-5-5**: 3 pass
- **claude-sonnet-5-5**: 3 pass
- **claude-haiku-5-5**: 3 pass

### ere-longest

Every regex engine a model has seen most often (Perl, PCRE, ECMAScript, Python, RE2's default) is leftmost-first, so 'a|ab' on 'abc' gives 'a'; POSIX wants the longest match at the leftmost start ('ab'), and backtracking engines cannot give that without exploring every path. The answer must also be fast: (a|aa)*b against 200,000 a's kills backtracking, and trying an NFA from every start position is quadratic, so the solution has to track match start positions inside one Thompson-NFA pass. On top of that the POSIX syntax has traps that Perl habits get wrong: no lazy quantifiers (a+? is (a+)?), stacked repetitions, '^'/'$' as assertions anywhere, '\' is literal inside brackets, ']' first in a bracket is literal, range and '-' rules, [:classes:], and exact invalid-pattern rules. 2,158 cases come from a slow set-semantics oracle and agree with the C++ reference; std::regex and regcomp are poisoned.

- **claude-opus-5-5**: 3 pass
- **claude-sonnet-5-5**: 3 pass
- **claude-haiku-5-5**: 3 pass

### floor-divmod

C++ division truncates toward zero, so floor division needs an adjustment when the signs differ. The usual one-liners have overflow bugs that only show up at the edges: INT64_MIN / -1 overflows (and traps on x86), and computing the remainder as a - q * b overflows for inputs like (INT64_MIN, 3), because q * b falls one step below INT64_MIN. The tests run every combination of edge values under -fsanitize=undefined, so any signed overflow is a failure even if the final answer happens to come out right.

- **claude-opus-5-5**: 3 pass
- **claude-sonnet-5-5**: 3 pass
- **claude-haiku-5-5**: 3 pass

### glob-match

fnmatch and regex translations get the semantics wrong: '*' must not cross '/', '**' is only special when it is a whole path segment, 'a/**/b' must also match 'a/b' (zero directories), and 'src/**' matches 'src/' but not 'src'. Character classes have the classic corner cases (']' first is literal, '-' first or last is literal, an unclosed '[' is a literal), classes never match '/', and backslash escapes. On top of that the tests include patterns like '*a*a*a*a*a*a*a*a*a*b' against long inputs, which make backtracking matchers exponential; a dynamic-programming matcher is needed.

- **claude-opus-5-5**: 2 pass, 1 wrong answer; most common failing checks: `test_cases[a/**/b-a/xb-False]`, `test_cases[**/b-xb-False]`, `test_random_against_oracle`
- **claude-sonnet-5-5**: 2 pass, 1 wrong answer; most common failing checks: `test_cases[a/**/b-a/xb-False]`, `test_cases[**/b-xb-False]`, `test_random_against_oracle`
- **claude-haiku-5-5**: 2 pass, 1 wrong answer; most common failing checks: `test_cases[a/**/b-a/xb-False]`, `test_cases[**/b-xb-False]`, `test_random_against_oracle`

### is-prime-u64

Miller-Rabin is well known; the details are not. (a * b) % n overflows uint64_t for n above 2**32, so modular multiplication needs a 128-bit intermediate or Montgomery arithmetic. The popular short base sets are only proven up to a bound: bases {2, 3, 5, 7} fail on 3215031751, and {2, 3, 5, 7, 11, 13, 17} fails on 341550071728321. A fixed set of twelve prime bases (2 through 37) is deterministic for all 64-bit inputs. The tests also cover 0, 1, 2, even numbers, Carmichael numbers, primes next to 2**64, and 300,000 calls under a time limit, which rules out trial division.

- **claude-opus-5-5**: 3 pass
- **claude-sonnet-5-5**: 3 pass
- **claude-haiku-5-5**: 3 pass

### json-canonical

json.loads + json.dumps(sort_keys=True) looks like the answer and is wrong in almost every detail. json.loads accepts NaN/Infinity, silently keeps the last of duplicate keys, accepts lone surrogate escapes, turns 1e400 into inf, keeps big integers exact (they must become doubles: 12345678901234567890 -> 12345678901234567000), and recurses (100,000-deep input must work). Python's float repr is not ECMAScript's (1e+16 vs 10000000000000000, 1e-05 vs 0.00001, 1e-07 vs 1e-7), and sort_keys orders by code point, not UTF-16 code units, so U+1F600 sorts after U+E000 instead of before. Expected outputs are cross-checked against an independent oracle (Python's json parser, Node's number formatting and default string sort); while building it, Node 24.19's own JSON.parse returned a wrong object key for one random document (repro in notes/).

- **claude-opus-5-5**: 3 pass
- **claude-sonnet-5-5**: 3 pass
- **claude-haiku-5-5**: 2 pass, 1 crash / error; most common failing checks: `crash / error`

### json-pointer

Short spec, many places to slip. Unescaping must replace '~1' before '~0', otherwise '~01' wrongly becomes '/' instead of '~1'. A '~' followed by anything else is an error. Array indexes must be canonical ('0' or no leading zeros); int() happily accepts '01', '+1', ' 1', '1_0' and full-width digits, and Python lists accept -1. '-' names the element past the end and is an error when resolving. bool is a subclass of int in Python but True is a JSON boolean, not a container. The tests check the exact exception type for each failure.

- **claude-opus-5-5**: 3 pass
- **claude-sonnet-5-5**: 3 pass
- **claude-haiku-5-5**: 3 pass

### parse-double

Converting a decimal string to the *nearest* double is easy to get almost right and hard to get exactly right. Accumulating digits in a double and scaling by a power of ten is off by an ulp on many inputs; long double helps but still fails near halfway points. The tests are built from exact halfway points between adjacent doubles (up to ~770 significant digits), the same points nudged by 10^-20, subnormals, the underflow boundary at 2^-1075, the overflow boundary at DBL_MAX plus half an ulp, signed zero, and huge exponents. Getting all of them requires exact big-integer comparison (or a full Eisel-Lemire plus fallback). The standard library parsers are poisoned at compile time.

- **claude-opus-5-5**: 3 pass
- **claude-sonnet-5-5**: 3 pass
- **claude-haiku-5-5**: 3 pass

### parse-int64

The standard library looks like it does this, but strtoll and std::stoll accept leading whitespace, a '0x' prefix in base 16, trailing garbage (unless you check endptr) and report overflow through errno or exceptions. Hand-written loops usually check for overflow *after* multiplying, which is undefined behaviour for signed integers; the tests are compiled with -fsanitize=undefined so that counts as a failure. The negative range is one larger than the positive one, so '-9223372036854775808' must parse while '9223372036854775808' must not. On failure the output must be left untouched.

- **claude-opus-5-5**: 3 pass
- **claude-sonnet-5-5**: 3 pass
- **claude-haiku-5-5**: 3 pass

### repeating-decimal

The arithmetic is textbook; the input handling is where solutions break. Python's int(), float(), str.isdigit() and the regex class \d all accept non-ASCII digits ('١٢' or '²'), and int() also strips surrounding whitespace and accepts '+' and '_' separators; the spec allows none of these. A regex anchored with '$' instead of fullmatch accepts a trailing newline. Output formatting has its own traps: 0.(9) is exactly 1 and must print as '1', and negative zero ('-0.(0)') must print as '0'. Inputs with thousands of digits rule out float shortcuts.

- **claude-opus-5-5**: 3 pass
- **claude-sonnet-5-5**: 2 pass, 1 wrong answer; most common failing checks: `test_long_inputs`
- **claude-haiku-5-5**: 3 pass

### rrule-expand

Not one trap but a dozen that interact, and the tests come from 700 random rules cross-checked against python-dateutil plus ~60 hand-written cases. Month-end and Feb 29 occurrences must be skipped, never clamped; ordinal BYDAY counts within the month or the year depending on FREQ and BYMONTH; BYDAY mixes plain and ordinal entries as a union (dateutil itself gets this wrong); BYSETPOS applies to the period's full date x time set before the dtstart cut; weekly periods align to WKST, which changes INTERVAL>1 results; BYWEEKNO numbers days by the week-year they belong to, with negative week numbers; date-only UNTIL is end-of-day; impossible rules must end; and the invalid-combination rules must raise. A solution that is right on the common cases still fails dozens of the random ones.

- **claude-opus-5-5**: 3 pass
- **claude-sonnet-5-5**: 3 pass
- **claude-haiku-5-5**: 3 pass

### semver-sort

Everyone 'knows' semver, so models write the common subset from memory: split on dots and compare. The spec's precedence rules for pre-release identifiers are where it goes wrong: numeric identifiers compare numerically (beta.2 < beta.11) but alphanumeric ones compare in ASCII order, numeric identifiers always rank below alphanumeric ones, a shorter identifier list ranks lower when it is a prefix of a longer one, and build metadata is ignored for precedence (so ties must keep input order). Validation is the second trap: leading zeros are illegal in numeric identifiers ('1.0.0-01') but legal inside alphanumeric ones ('1.0.0-0a'), and empty identifiers ('1.0.0-a..b', '1.0.0+') are invalid.

- **claude-opus-5-5**: 3 pass
- **claude-sonnet-5-5**: 3 pass
- **claude-haiku-5-5**: 2 pass, 1 crash / error; most common failing checks: `crash / error`

### utf8-validate

The bit-pattern view of UTF-8 (110xxxxx 10xxxxxx ...) is what most people remember, and it accepts byte sequences the standard forbids: overlong encodings (C0 80, E0 80 80, F0 80 80 80), UTF-16 surrogates (ED A0 80 to ED BF BF) and code points above U+10FFFF (F4 90 80 80 and up, plus lead bytes F5 to FF). The second-byte ranges in Unicode's Table 3-7 are the precise rule. The tests also check exactly *which* index is reported for truncated sequences and stray continuation bytes, and run on 64 MB of input under a time limit, using signed char safely.

- **claude-opus-5-5**: 3 pass
- **claude-sonnet-5-5**: 3 pass
- **claude-haiku-5-5**: 3 pass

### window-medians

Three things have to hold at once. Exactness: values go up to 10**18 and the even-window median is a floor of an average, so statistics.median (which returns a float) and int((a+b)/2) both give wrong answers, the latter also rounding negatives toward zero. Speed: with 200,000 values and a window of 100,000, re-sorting every window or doing list insert/remove is too slow; you need two heaps with lazy deletion or an order-statistics structure. Correct lazy deletion with many duplicate values is the usual source of bugs.

- **claude-opus-5-5**: 3 pass
- **claude-sonnet-5-5**: 3 pass
- **claude-haiku-5-5**: 3 pass
