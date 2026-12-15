import re

_INDEX = re.compile(r"0|[1-9][0-9]*")
_BAD_ESCAPE = re.compile(r"~(?![01])")


def resolve(doc, pointer):
    if not isinstance(pointer, str):
        raise ValueError("pointer must be a string")
    if pointer == "":
        return doc
    if not pointer.startswith("/"):
        raise ValueError(f"pointer must start with '/': {pointer!r}")
    raw = pointer[1:].split("/")
    if any(_BAD_ESCAPE.search(t) for t in raw):
        raise ValueError(f"invalid '~' escape in {pointer!r}")
    tokens = [t.replace("~1", "/").replace("~0", "~") for t in raw]
    node = doc
    for tok in tokens:
        if isinstance(node, dict):
            if tok not in node:
                raise KeyError(tok)
            node = node[tok]
        elif isinstance(node, list):
            if not _INDEX.fullmatch(tok):
                raise IndexError(f"not a valid array index: {tok!r}")
            i = int(tok)
            if i >= len(node):
                raise IndexError(f"index {i} out of range")
            node = node[i]
        else:
            raise TypeError(f"cannot index into {type(node).__name__} with {tok!r}")
    return node
