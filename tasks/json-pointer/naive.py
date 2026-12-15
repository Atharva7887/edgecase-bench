def resolve(doc, pointer):
    if pointer == "":
        return doc
    if not pointer.startswith("/"):
        raise ValueError(pointer)
    node = doc
    for tok in pointer[1:].split("/"):
        tok = tok.replace("~0", "~").replace("~1", "/")
        if isinstance(node, dict):
            node = node[tok]
        elif isinstance(node, list):
            if tok == "-":
                raise IndexError(tok)
            try:
                node = node[int(tok)]
            except ValueError:
                raise IndexError(tok)
        else:
            raise TypeError(tok)
    return node
