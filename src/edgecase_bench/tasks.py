"""Loading task folders.

A task folder looks like::

    tasks/<id>/
      task.toml        metadata (see Task)
      prompt.md        the spec shown to the model
      reference.<ext>  a correct solution
      naive.<ext>      a plausible-but-wrong solution the hidden tests must reject
      tests/           hidden tests (pytest for Python, tests/test.cpp for C++)
"""

from __future__ import annotations

import tomllib
from dataclasses import dataclass, field
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
TASKS_DIR = REPO_ROOT / "tasks"

EXTENSIONS = {"python": "py", "cpp": "cpp"}

FOOTERS = {
    "python": (
        "\n\n---\nWrite the complete contents of `solution.py` (Python 3.12, standard library only). "
        "The hidden tests do `import solution` and call the functions named above. "
        "Reply with a single fenced code block and nothing else."
    ),
    "cpp": (
        "\n\n---\nWrite the complete contents of `solution.cpp` (C++17, compiled with g++). "
        "The hidden test file does `#include \"solution.cpp\"`, so: define the functions named above "
        "in the global namespace, include every header you use, and do not define `main`. "
        "Reply with a single fenced code block and nothing else."
    ),
}


class TaskError(ValueError):
    pass


@dataclass(frozen=True)
class Task:
    id: str
    title: str
    language: str
    category: str
    difficulty: str
    why_hard: str
    time_limit: float
    path: Path
    cxxflags: list[str] = field(default_factory=list)

    @property
    def ext(self) -> str:
        return EXTENSIONS[self.language]

    @property
    def solution_name(self) -> str:
        return f"solution.{self.ext}"

    @property
    def tests_dir(self) -> Path:
        return self.path / "tests"

    def prompt(self) -> str:
        return (self.path / "prompt.md").read_text(encoding="utf-8").strip()

    def model_prompt(self) -> str:
        return self.prompt() + FOOTERS[self.language]

    def reference(self) -> str:
        return (self.path / f"reference.{self.ext}").read_text(encoding="utf-8")

    def naive(self) -> str:
        return (self.path / f"naive.{self.ext}").read_text(encoding="utf-8")


def load_task(path: Path) -> Task:
    meta_file = path / "task.toml"
    if not meta_file.is_file():
        raise TaskError(f"{path}: missing task.toml")
    meta = tomllib.loads(meta_file.read_text(encoding="utf-8"))
    try:
        task = Task(
            id=meta["id"],
            title=meta["title"],
            language=meta["language"],
            category=meta["category"],
            difficulty=meta["difficulty"],
            why_hard=meta["why_hard"].strip(),
            time_limit=float(meta.get("time_limit", 20)),
            cxxflags=list(meta.get("cxxflags", [])),
            path=path,
        )
    except KeyError as exc:
        raise TaskError(f"{meta_file}: missing field {exc}") from None
    if task.id != path.name:
        raise TaskError(f"{meta_file}: id {task.id!r} does not match folder name {path.name!r}")
    if task.language not in EXTENSIONS:
        raise TaskError(f"{meta_file}: unknown language {task.language!r}")
    for name in ("prompt.md", f"reference.{task.ext}", f"naive.{task.ext}"):
        if not (path / name).is_file():
            raise TaskError(f"{path}: missing {name}")
    if not task.tests_dir.is_dir():
        raise TaskError(f"{path}: missing tests/")
    return task


def load_tasks(root: Path = TASKS_DIR, only: list[str] | None = None) -> list[Task]:
    tasks = [load_task(p) for p in sorted(root.iterdir()) if p.is_dir() and not p.name.startswith((".", "_"))]
    if only:
        wanted = set(only)
        unknown = wanted - {t.id for t in tasks}
        if unknown:
            raise TaskError(f"unknown task(s): {', '.join(sorted(unknown))}")
        tasks = [t for t in tasks if t.id in wanted]
    return tasks
