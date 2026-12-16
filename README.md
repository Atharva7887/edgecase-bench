# edgecase-bench

[![ci](https://github.com/Atharva7887/edgecase-bench/actions/workflows/ci.yml/badge.svg)](https://github.com/Atharva7887/edgecase-bench/actions/workflows/ci.yml)

Seventeen hand-written coding tasks in **Python and C++**, each built around one specific trap, and
a harness that runs model-written solutions in a locked-down Docker sandbox against hidden tests.

The traps are the kind that catch plausible code: a spec rule that memory gets wrong, an overflow,
a performance cliff, an ordering rule. Each one is written down, and each task ships a
plausible-but-wrong solution that the hidden tests are proven to reject.

**The headline result is a negative one.** The tasks were written to catch frontier models, and the
current Claude models mostly aren't caught: across 3 samples each, every task was solved at least
once by every model, and single-sample pass rates are 95% and up. What they still get wrong is
narrow and consistent (see [What still fails](#what-still-fails)). Hard single-shot tasks for 2026-era models need to be much
larger than one function with one trap.

**A second round did not change that.** Three much bigger tasks, each a full spec with a dozen
interacting rules and 800-2,200 generated test cases checked against an independent oracle
(iCalendar RRULE expansion, RFC 8785 canonical JSON, POSIX leftmost-longest regex in linear time),
were solved by 26 of 27 samples (8 of Haiku's 9). Long, precise specs are
exactly what these models are good at; what still catches them is a behaviour the spec implies
but does not spell out (glob-match) or an environment limit nobody mentioned (repeating-decimal).

**Results site:** https://atharva7887.github.io/edgecase-bench/ · **Full report:** [results/RESULTS.md](results/RESULTS.md)

<!-- RESULTS:START -->
| Model | pass@1 | pass@3 | tasks never solved | mean share of tests passed |
|---|---|---|---|---|
| claude-opus-5-5 | 98% | 100% | 0/17 | 100% |
| claude-sonnet-5-5 | 96% | 100% | 0/17 | 100% |
| claude-haiku-5-5 | 94% | 100% | 0/17 | 96% |

One sample per call, Claude Code CLI with no tools (`claude-cli:<model>`), runs 2026-12-15 (14 original tasks) and 2026-12-16 (3 spec-heavy tasks). Per-task results and failure analysis: [results/RESULTS.md](results/RESULTS.md).
<!-- RESULTS:END -->

### What still fails

6 of 153 samples failed, and they are informative:

- **glob-match, all three models, one sample each, the same failing checks:** `a/**/b` matched
  `a/xb` and `**/b` matched `xb`, i.e. `**` was treated as "any characters" instead of "zero or more
  whole path segments", the classic regex-translation shortcut.
- **repeating-decimal (Sonnet):** `int()` on a 4,501-digit string hits CPython's
  `int_max_str_digits` limit (4,300 by default since 3.11). It passed the other 60 tests.
- **semver-sort (Haiku):** left a `# placeholder, replaced below` line that is not valid Python.
- **json-canonical (Haiku, one sample):** crashed the test process outright (no test results), most
  likely a recursive parser hitting the 100,000-deep nesting test.

Things that did *not* catch them: signed-overflow UB (checked with UBSan), `INT64_MIN / -1`,
64-bit Miller-Rabin base sets, RFC 6901 unescape order, CSV quoting rules, SCC-only cycle
reporting, and correctly rounded decimal-to-double parsing with `strtod` banned: all 9 samples passed
all 3,432 cases (the one I read does exact big-integer long division).


## The tasks

| Task | Lang | The trap |
|---|---|---|
| [semver-sort](tasks/semver-sort/prompt.md) | Python | SemVer pre-release precedence (numeric vs ASCII identifiers, prefix rule), build metadata ignored but sort must stay stable, leading-zero validation |
| [allocate-cents](tasks/allocate-cents/prompt.md) | Python | Largest-remainder split of money: floats lose cents above 2^53, negative totals, index tie-break |
| [csv-parse](tasks/csv-parse/prompt.md) | Python | RFC 4180 with every ambiguity pinned down; the `csv` module is wrong on 4 of them |
| [build-order](tasks/build-order/prompt.md) | Python | Lexicographically smallest topological order, and *only* the nodes on a cycle (SCCs), on 100k-long chains |
| [glob-match](tasks/glob-match/prompt.md) | Python | `**` segments, classes, escapes, and patterns that make backtracking matchers exponential |
| [repeating-decimal](tasks/repeating-decimal/prompt.md) | Python | `0.1(6)` to `1/6`; `int()`, `\d` and `isdigit()` accept non-ASCII digits, `$` accepts a trailing newline |
| [json-pointer](tasks/json-pointer/prompt.md) | Python | RFC 6901 unescape order (`~01`), canonical array indexes, exact exception types |
| [window-medians](tasks/window-medians/prompt.md) | Python | Exact floor medians of 10^18-sized ints in sliding windows of 200k values, fast |
| [is-prime-u64](tasks/is-prime-u64/prompt.md) | C++ | Deterministic Miller-Rabin for all 64-bit inputs: 128-bit mulmod, base sets that are actually proven |
| [utf8-validate](tasks/utf8-validate/prompt.md) | C++ | Overlongs, surrogates, > U+10FFFF, and exactly which index to report, on 64 MB |
| [parse-int64](tasks/parse-int64/prompt.md) | C++ | Overflow detection without signed-overflow UB, `INT64_MIN`, strtoll's leniency |
| [floor-divmod](tasks/floor-divmod/prompt.md) | C++ | `INT64_MIN / -1`, and `a - q*b` overflowing for `(INT64_MIN, 3)` |
| [count-inversions](tasks/count-inversions/prompt.md) | C++ | 1.25e13 inversions overflow `int`, ties, 5M elements |
| [parse-double](tasks/parse-double/prompt.md) | C++ | Correctly rounded decimal to double with `strtod` poisoned: exact halfway points up to ~770 digits, subnormals, the 2^-1075 and DBL_MAX + ½ulp boundaries |
| [rrule-expand](tasks/rrule-expand/prompt.md) | Python | iCalendar RRULE without dateutil: no month-end clamping, ordinal BYDAY scope, BYSETPOS before the dtstart cut, WKST-aligned weeks, BYWEEKNO week-years; 813 cases, 700 of them random rules cross-checked against dateutil |
| [json-canonical](tasks/json-canonical/prompt.md) | Python | RFC 8785: strict I-JSON parse (duplicates, lone surrogates, 1e400), integers as doubles, ECMAScript number format, UTF-16 key order, 100k-deep nesting |
| [ere-longest](tasks/ere-longest/prompt.md) | C++ | POSIX leftmost-longest (not Perl leftmost-first) in one linear NFA pass; no lazy quantifiers, `\` literal in brackets; 2,158 cases from a set-semantics oracle |

Each task's `task.toml` has a `why_hard` paragraph explaining the trap in full.

## How a task is checked

```
tasks/<id>/
  task.toml        metadata and the "why_hard" write-up
  prompt.md        the spec the model sees
  reference.*      a correct solution
  naive.*          a plausible-but-wrong solution
  tests/           hidden tests: pytest for Python, a small C++ harness for C++
```

`ecb validate` proves two things about every task, in CI, on every push:

1. the reference solution passes **every** hidden test, and
2. the naive solution **fails at least one**: if the tests can't catch the task's own trap,
   the task is broken.

Tests mix fixed edge cases with seeded random checks against an **independent oracle** written
inside the test file (a brute force, a regex translation, `__int128` arithmetic, a Fenwick tree,
a re-encoding UTF-8 decoder), so the reference solutions are cross-checked rather than trusted.
This works in both directions: while the suite was being built, validation caught two bugs in the
tests themselves (a wrong hand-computed expectation and an out-of-bounds read in a C++ test).

C++ tests compile with `-O2 -fsanitize=undefined -fno-sanitize-recover`, so signed overflow is a
failure even when the final answer happens to be right.

## The sandbox

Model code only runs inside a throwaway container (`sandbox/Dockerfile`):

- `--network none`, `--read-only` root, writable `/tmp` tmpfs only
- `--cap-drop ALL`, `no-new-privileges`, runs as `nobody`
- 1 CPU, 1 GB memory (no swap), 256 pids, per-task wall-clock limit

The `local` backend exists for CI and for the repo's own reference solutions; `ecb run` refuses it
for model output unless you pass `--unsafe-local`.

## Running it

```bash
pip install -e ".[dev]"
ecb list
ecb validate                       # builds the sandbox image on first use
ecb run --model claude-cli:claude-sonnet-5-5 --samples 3
ecb report results/runs.jsonl      # writes results/RESULTS.md and docs/index.html
```

Model specs:

| Spec | Uses |
|---|---|
| `claude-cli:<model>` | the local Claude Code CLI (`claude -p`), with no tools, from an empty temp directory so the model cannot read the hidden tests |
| `anthropic:<model>` | Anthropic Messages API, `ANTHROPIC_API_KEY` |
| `openai:<model>` | any OpenAI-compatible endpoint, `OPENAI_API_KEY` and optional `OPENAI_BASE_URL` |

Runs are resumable: `ecb run` skips samples already in the output file.

Scoring uses the unbiased pass@k estimator from Chen et al. (2021). A sample passes only if it
passes every hidden test; the report also shows the share of tests passed and the most common
failing checks per model and task.

## Limitations

- 14 tasks and 3 samples per model is small: treat per-task numbers as anecdotes, and the
  aggregate as a rough signal.
- The tasks are public now, so future models may have seen them.
- Single-shot only: the model gets one prompt, no feedback, no tools. Agentic setups with a test
  runner would do better on several of these.

## Layout

```
src/edgecase_bench/   cli, task loading, sandbox, in-container runner, model adapters, scoring, report
sandbox/Dockerfile    the sandbox image
tasks/                the benchmark
tests/                unit tests for the harness
results/              raw results (JSONL) and RESULTS.md
docs/                 the static results site (GitHub Pages)
```

MIT licensed.
