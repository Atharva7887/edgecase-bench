def parse_csv(text):
    rows = []
    if not text:
        return rows
    row, field = [], []
    # states: "start" (start of a field), "line" (start of a record),
    # "plain" (inside an unquoted field), "quoted", "closed" (just after a closing quote)
    state = "line"
    i, n = 0, len(text)
    while i < n:
        c = text[i]
        if state == "quoted":
            if c == '"':
                if i + 1 < n and text[i + 1] == '"':
                    field.append('"')
                    i += 2
                    continue
                state = "closed"
                i += 1
                continue
            j = text.find('"', i)
            if j == -1:
                raise ValueError("unterminated quoted field")
            field.append(text[i:j])
            i = j
            continue
        is_crlf = c == "\r" and i + 1 < n and text[i + 1] == "\n"
        if c == "," :
            row.append("".join(field))
            field = []
            state = "start"
            i += 1
        elif c == "\n" or is_crlf:
            row.append("".join(field))
            rows.append(row)
            row, field = [], []
            state = "line"
            i += 2 if is_crlf else 1
        elif state == "closed":
            raise ValueError(f"unexpected character {c!r} after closing quote at offset {i}")
        elif c == '"' and state in ("start", "line"):
            state = "quoted"
            i += 1
        else:
            field.append(c)
            state = "plain"
            i += 1
    if state == "quoted":
        raise ValueError("unterminated quoted field")
    if state != "line":
        row.append("".join(field))
        rows.append(row)
    return rows
