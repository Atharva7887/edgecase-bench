"""Runner outcome classification, using the local backend on a tiny throwaway Python task."""
from pathlib import Path

import pytest

from edgecase_bench.sandbox import run_candidate
from edgecase_bench.tasks import load_task

TEST_FILE = '''
from solution import add

def test_small():
    assert add(1, 2) == 3

def test_negative():
    assert add(-1, -1) == -2
'''


@pytest.fixture()
def task(tmp_path: Path):
    d = tmp_path / "add"
    (d / "tests").mkdir(parents=True)
    (d / "task.toml").write_text(
        'id = "add"\ntitle = "Add"\nlanguage = "python"\ncategory = "demo"\n'
        'difficulty = "easy"\nwhy_hard = "it is not"\ntime_limit = 5\n')
    (d / "prompt.md").write_text("# Add\n")
    (d / "reference.py").write_text("def add(a, b):\n    return a + b\n")
    (d / "naive.py").write_text("def add(a, b):\n    return abs(a + b)\n")
    (d / "tests" / "test_add.py").write_text(TEST_FILE)
    return load_task(d)


def test_pass(task):
    res = run_candidate(task, task.reference(), backend="local")
    assert (res.outcome, res.passed, res.total) == ("pass", 2, 2)


def test_fail_counts_tests(task):
    res = run_candidate(task, task.naive(), backend="local")
    assert (res.outcome, res.passed, res.total) == ("fail", 1, 2)


def test_import_error_is_runtime_error(task):
    res = run_candidate(task, "this is not python(", backend="local")
    assert res.outcome == "runtime_error"


def test_timeout(task):
    res = run_candidate(task, "import time\ntime.sleep(30)\ndef add(a, b):\n    return a + b\n", backend="local")
    assert res.outcome == "timeout"


def test_unknown_backend(task):
    with pytest.raises(ValueError):
        run_candidate(task, "", backend="cloud")
