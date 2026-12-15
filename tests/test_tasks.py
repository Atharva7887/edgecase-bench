from pathlib import Path

import pytest

from edgecase_bench.tasks import TaskError, load_task, load_tasks


def test_all_repo_tasks_load():
    tasks = load_tasks()
    assert len(tasks) >= 13
    ids = [t.id for t in tasks]
    assert len(ids) == len(set(ids))
    for t in tasks:
        assert t.language in ("python", "cpp")
        assert t.why_hard and t.time_limit > 0
        assert t.prompt().startswith("# ")
        assert "single fenced code block" in t.model_prompt()


def test_cpp_tasks_ship_the_harness():
    for t in load_tasks():
        if t.language == "cpp":
            assert (t.tests_dir / "check.hpp").is_file()
            assert (t.tests_dir / "test.cpp").read_text().startswith('#include "solution.cpp"')


def test_filter_and_unknown():
    assert [t.id for t in load_tasks(only=["csv-parse"])] == ["csv-parse"]
    with pytest.raises(TaskError):
        load_tasks(only=["nope"])


def _make(tmp: Path, **overrides):
    d = tmp / "demo"
    (d / "tests").mkdir(parents=True)
    meta = {"id": "demo", "title": "Demo", "language": "python", "category": "x", "difficulty": "easy",
            "why_hard": "because"}
    meta.update(overrides)
    (d / "task.toml").write_text("\n".join(f'{k} = "{v}"' for k, v in meta.items()))
    for name in ("prompt.md", "reference.py", "naive.py"):
        (d / name).write_text("# x\n")
    return d


def test_load_task_checks(tmp_path):
    assert load_task(_make(tmp_path)).id == "demo"


def test_id_must_match_folder(tmp_path):
    with pytest.raises(TaskError):
        load_task(_make(tmp_path, id="other"))


def test_unknown_language(tmp_path):
    with pytest.raises(TaskError):
        load_task(_make(tmp_path, language="cobol"))
