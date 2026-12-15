import pytest

from solution import resolve

RFC_DOC = {
    "foo": ["bar", "baz"], "": 0, "a/b": 1, "c%d": 2, "e^f": 3, "g|h": 4, "i\\j": 5,
    'k"l': 6, " ": 7, "m~n": 8,
}


@pytest.mark.parametrize("pointer,expected", [
    ("", RFC_DOC), ("/foo", ["bar", "baz"]), ("/foo/0", "bar"), ("/", 0), ("/a~1b", 1),
    ("/c%d", 2), ("/e^f", 3), ("/g|h", 4), ("/i\\j", 5), ('/k"l', 6), ("/ ", 7), ("/m~0n", 8),
])
def test_rfc6901_examples(pointer, expected):
    assert resolve(RFC_DOC, pointer) == expected


DOC = {"a/b": [10, {"~x": True}], "": 5, "~1": "tilde-one", "/": "slash", "nums": list(range(12)),
       "nested": {"": {"": "deep"}}, "flag": True, "none": None, "0": "zero-key", "list0": [[["x"]]]}


@pytest.mark.parametrize("pointer,expected", [
    ("/a~1b/1/~0x", True), ("/", 5), ("/~01", "tilde-one"), ("/~1", "slash"), ("/nums/10", 10),
    ("/nums/0", 0), ("/nested//", "deep"), ("/none", None), ("/0", "zero-key"), ("/list0/0/0/0", "x"),
    ("/flag", True),
])
def test_resolves(pointer, expected):
    assert resolve(DOC, pointer) == expected


def test_returns_same_object():
    assert resolve(DOC, "/nums") is DOC["nums"]


@pytest.mark.parametrize("pointer,exc", [
    ("a", ValueError), ("nums/0", ValueError), ("/~2", ValueError), ("/~", ValueError), ("/a~", ValueError),
    ("/missing/~x", ValueError), ("/nums/0/~", ValueError),
    ("/missing", KeyError), ("/A~1b", KeyError), ("/~0", KeyError), ("/nested/x", KeyError),
    ("/nums/01", IndexError), ("/nums/12", IndexError), ("/nums/-", IndexError), ("/nums/-1", IndexError),
    ("/nums/+1", IndexError), ("/nums/ 1", IndexError), ("/nums/1_0", IndexError), ("/nums/１", IndexError),
    ("/nums/", IndexError), ("/nums/1.0", IndexError), ("/nums/0x1", IndexError),
    ("/nums/99999999999999999999", IndexError), ("/nums/٣", IndexError),
    ("/flag/0", TypeError), ("/none/x", TypeError), ("/a~1b/0/0", TypeError), ("//x", TypeError),
    ("/a~1b/1/~0x/0", TypeError),
])
def test_errors(pointer, exc):
    with pytest.raises(exc):
        resolve(DOC, pointer)


def test_error_types_are_distinct():
    # KeyError is a LookupError like IndexError; make sure the right one is raised
    with pytest.raises(IndexError):
        try:
            resolve(DOC, "/nums/40")
        except KeyError:
            pytest.fail("raised KeyError for a list index")
    with pytest.raises(KeyError):
        try:
            resolve(DOC, "/nope")
        except IndexError:
            pytest.fail("raised IndexError for a dict key")


def test_string_is_not_indexable():
    with pytest.raises(TypeError):
        resolve({"s": "hello"}, "/s/0")


def test_bool_and_int_are_leaves():
    with pytest.raises(TypeError):
        resolve([True], "/0/0")
    with pytest.raises(TypeError):
        resolve({"n": 3}, "/n/0")


def test_deep_document():
    doc = cur = {}
    for _ in range(5000):
        cur["k"] = {}
        cur = cur["k"]
    cur["k"] = "bottom"
    assert resolve(doc, "/k" * 5001) == "bottom"
