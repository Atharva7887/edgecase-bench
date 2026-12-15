import random

import pytest

from solution import parse_csv


@pytest.mark.parametrize("text,expected", [
    ('a,b\r\n"x,y",""""\n', [["a", "b"], ["x,y", '"']]),
    ('"multi\nline",z', [["multi\nline", "z"]]),
    (",\n", [["", ""]]),
    ("", []),
    ("a", [["a"]]),
    ("a\n", [["a"]]),
    ("a\n\n", [["a"], [""]]),
    ("\n", [[""]]),
    ("\n\n", [[""], [""]]),
    ("a,", [["a", ""]]),
    (",", [["", ""]]),
    ('""', [[""]]),
    ('"",""\r\n', [["", ""]]),
    ('ab"c,d', [['ab"c', "d"]]),
    ('a""b', [['a""b']]),
    ("a\rb,c", [["a\rb", "c"]]),
    ("a\r", [["a\r"]]),
    ('"a\r\nb"\r\nc', [["a\r\nb"], ["c"]]),
    ('"a,b\n""c"""', [['a,b\n"c"']]),
    ("x\r\n\r\ny", [["x"], [""], ["y"]]),
    ('" spaced "', [[" spaced "]]),
    (' "a"', [[' "a"']]),
    ("é,ü\n", [["é", "ü"]]),
])
def test_examples(text, expected):
    assert parse_csv(text) == expected


@pytest.mark.parametrize("text", [
    '"abc', '"a""', 'x,"y', '"a"b', '"a" ,b', '"a""b"c', '"a"\rb', 'a\n"b"x\n',
])
def test_invalid_raises(text):
    with pytest.raises(ValueError):
        parse_csv(text)


def _field_to_csv(field, rng):
    must_quote = any(ch in field for ch in ',"\r\n') or field.startswith('"')
    if must_quote or (rng.random() < 0.2):
        return '"' + field.replace('"', '""') + '"'
    return field


def test_random_round_trip():
    rng = random.Random(99)
    alphabet = ['a', 'b', ' ', ',', '"', '\n', '\r', 'é']
    for _ in range(3000):
        rows = []
        for _ in range(rng.randint(1, 5)):
            rows.append(["".join(rng.choice(alphabet) for _ in range(rng.randint(0, 5)))
                         for _ in range(rng.randint(1, 4))])
        text = "".join(",".join(_field_to_csv(f, rng) for f in row) + rng.choice(["\n", "\r\n"])
                       for row in rows)
        # An unquoted field that ends in "\r" followed by a "\n" terminator reads back differently,
        # so the generator always quotes fields containing "\r" (see must_quote above).
        assert parse_csv(text) == rows, repr(text)


def test_large_input():
    row = 'id,"name, with comma","quote "" inside",plain\n'
    text = row * 60_000
    rows = parse_csv(text)
    assert len(rows) == 60_000
    assert rows[0] == ["id", "name, with comma", 'quote " inside', "plain"]
    assert rows[-1] == rows[0]


def test_large_quoted_field():
    big = "x" * 2_000_000
    assert parse_csv('"' + big + '",y') == [[big, "y"]]
