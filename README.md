# edgecase-bench

[![ci](https://github.com/Atharva7887/edgecase-bench/actions/workflows/ci.yml/badge.svg)](https://github.com/Atharva7887/edgecase-bench/actions/workflows/ci.yml)

Fourteen hand-written coding tasks in **Python and C++** that frontier LLMs tend to get wrong, and a
harness that runs model-written solutions in a locked-down Docker sandbox against hidden tests.

Every task is built around one specific trap, and the trap is written down: a spec rule that
memory gets wrong, an overflow, a performance cliff, an ordering rule. The point of the project is
the task design, not the leaderboard.

**Results site:** https://atharva7887.github.io/edgecase-bench/ · **Full report:** [results/RESULTS.md](results/RESULTS.md)

<!-- RESULTS:START -->
<!-- RESULTS:END -->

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
