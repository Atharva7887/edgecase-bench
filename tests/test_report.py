from edgecase_bench.report import build_html, build_markdown, write_reports
from edgecase_bench.tasks import load_tasks

RECORDS = [
    {"model": "claude-cli:a", "task": "csv-parse", "sample": 0, "outcome": "pass", "passed": 3, "total": 3, "log": ""},
    {"model": "claude-cli:a", "task": "csv-parse", "sample": 1, "outcome": "fail", "passed": 2, "total": 3,
     "log": "FAILED tests/test_hidden.py::test_examples[\\n-expected3] - AssertionError"},
    {"model": "claude-cli:b", "task": "csv-parse", "sample": 0, "outcome": "timeout", "passed": 0, "total": 0, "log": ""},
    {"model": "claude-cli:b", "task": "is-prime-u64", "sample": 0, "outcome": "fail", "passed": 40, "total": 44,
     "log": "PASS x\nFAIL composite 3215031751\n"},
]


def test_markdown_contents():
    md = build_markdown(RECORDS, load_tasks())
    assert "| a | 50% |" in md
    assert "`composite 3215031751`" in md
    assert "1 timeout" in md


def test_html_is_escaped_and_complete():
    page = build_html(RECORDS, load_tasks())
    assert page.startswith("<!DOCTYPE html>")
    assert "<script" not in page
    assert "csv-parse" in page and "is-prime-u64" in page


def test_write_reports(tmp_path):
    md, html = write_reports(RECORDS, load_tasks(), tmp_path / "r.md", tmp_path / "site" / "index.html")
    assert md.exists() and html.exists()
    assert (tmp_path / "site" / "results.json").read_text().count('"model"') == 4
