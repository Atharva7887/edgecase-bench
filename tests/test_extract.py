from edgecase_bench.extract import extract_code


def test_prefers_language_tagged_block():
    text = "Here:\n```text\nnot code\n```\n```python\ndef f():\n    return 1\n```\n"
    assert extract_code(text, "python") == "def f():\n    return 1\n"


def test_picks_longest_tagged_block():
    text = "```python\nx = 1\n```\nand the full thing\n```python\nimport os\n\ndef f():\n    pass\n```"
    assert "def f()" in extract_code(text, "python")


def test_cpp_aliases():
    text = "```c++\nint f() { return 1; }\n```"
    assert extract_code(text, "cpp") == "int f() { return 1; }\n"


def test_untagged_block_used_as_fallback():
    assert extract_code("```\nprint(1)\n```", "python") == "print(1)\n"


def test_unclosed_fence_still_extracted():
    assert extract_code("```python\ndef g():\n    return 2\n", "python") == "def g():\n    return 2\n"


def test_no_code():
    assert extract_code("I cannot do that.", "python") is None
    assert extract_code("```python\n   \n```", "python") is None


def test_backticks_inside_code_do_not_end_block():
    text = '```python\ns = "``"\ndef f():\n    return s\n```'
    assert extract_code(text, "python") == 's = "``"\ndef f():\n    return s\n'
