# edgecase-bench — design

## Intent

A small, hand-written benchmark of coding tasks that frontier LLMs tend to get
wrong, with a harness that runs model-written solutions against hidden tests in
a sandbox and reports where and why they fail. The point is the tasks: each one
is built around a specific trap (an edge case in a spec, an overflow, a
performance cliff, an ordering rule) and documents that trap.

## Goals

- ~15 original tasks in Python and C++, each with a precise spec, a reference
  solution, a *plausible-but-wrong* solution, and hidden tests.
- Every task is self-checking: `ecb validate` proves the reference passes all
  hidden tests **and** the plausible-but-wrong solution fails at least one. A
  task whose tests do not catch its own trap is a broken task.
- Model-generated code only ever runs inside a locked-down Docker container
  (no network, CPU/memory/pid limits, read-only root, wall-clock timeout).
- Model adapters: Claude Code CLI (no API key needed), Anthropic API, and any
  OpenAI-compatible API.
- Scoring: per-sample outcome (pass / wrong answer / compile error / runtime
  error / timeout / no code), fraction of tests passed, and unbiased pass@k.
- A static results site (GitHub Pages) and a Markdown report.

## Non-goals

- Not a leaderboard of many models; a few models, run honestly, is enough.
- No LLM-as-judge; grading is tests only.
- No agentic / multi-turn solving: one prompt in, one solution out.

## Anti-goals

- Tasks that are just well-known LeetCode problems models have memorised.
- Flaky tests (timing-sensitive concurrency, random seeds without fixing).
- Running untrusted model code on the host.

## Approaches considered

1. **Benchmark of hand-written hard tasks + sandboxed harness** (chosen). It
   directly shows the skill of designing tasks frontier models fail, in more
   than one language.
2. Upgrade the existing protein repo into a contact-prediction benchmark.
   Strong domain fit, but says nothing about general programming and C++.
   Kept as a possible follow-up.
3. Polish the Invoice Generator. A CRUD app; low ceiling. Dropped.

## Design

```
tasks/<id>/
  task.toml        id, title, language (python|cpp), category, why_hard, time limit
  prompt.md        the spec shown to the model, including the exact signature
  reference.py|cpp correct solution
  naive.py|cpp     plausible-but-wrong solution that the tests must reject
  tests/           hidden tests (pytest for Python, a C++ test driver for C++)
src/edgecase_bench/
  tasks.py         load and validate task folders
  sandbox.py       run a candidate against a task's hidden tests (docker | local)
  models.py        adapters: claude-cli, anthropic, openai-compatible
  extract.py       pull the solution code block out of a model response
  scoring.py       outcomes, pass@k
  report.py        results JSONL -> results.md and docs/index.html
  cli.py           `ecb list | validate | run | report`
sandbox/Dockerfile python:3.12-slim + g++ + pytest
```

- Python tasks: candidate saved as `solution.py`; tests `import solution`.
  Pass/fail counted from pytest's JUnit XML.
- C++ tasks: candidate saved as `solution.cpp`; `tests/test.cpp` `#include`s it
  and prints `RESULT <passed> <total>` and one line per failure. Compiled with
  `g++ -std=c++17 -O2`.
- Tests mix fixed edge cases with seeded randomised checks against a brute-force
  oracle inside the test file, so references are cross-checked, not trusted.
- The `local` backend exists for CI and for validating the repo's own trusted
  reference/naive solutions. Model output is refused on `local` unless
  `--unsafe-local` is passed.
- The Claude CLI adapter runs `claude -p` with no tools, from an empty temporary
  directory, so the model cannot see the hidden tests.

## Left to the builder

Exact task list and their traps, report styling, CLI flag names.
