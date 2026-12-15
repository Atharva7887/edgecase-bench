# Parse CSV text

Implement:

```python
def parse_csv(text: str) -> list[list[str]]:
```

Parse `text` into a list of records, each a list of field strings, using these rules
(RFC 4180 with every ambiguity pinned down):

- Records end at a line terminator: `"\r\n"` or `"\n"`. A lone `"\r"` (not followed by `"\n"`)
  is an ordinary character.
- Fields are separated by `,`. A record with no commas has one field; an empty line is a record
  with one empty field `[""]`.
- A line terminator at the very end of `text` ends the last record and does **not** start a new
  one. So `"a\n"` is `[["a"]]`, but `"a\n\n"` is `[["a"], [""]]`. Empty `text` is `[]`.
- A field is *quoted* if its first character is `"`. Inside a quoted field, `,`, `"\r"` and `"\n"`
  are literal (kept exactly as they appear), and `""` stands for one `"`. The field ends at the next
  single `"`.
- After the closing quote of a quoted field, the next character must be `,`, a line terminator,
  or the end of `text`. Anything else raises `ValueError`.
- A quoted field that is never closed raises `ValueError`.
- In an unquoted field, `"` is an ordinary character (`ab"c` is the field `ab"c`).

Examples:

```python
parse_csv('a,b\r\n"x,y",""""\n')  == [["a", "b"], ["x,y", '"']]
parse_csv('"multi\nline",z')       == [["multi\nline", "z"]]
parse_csv(',\n')                   == [["", ""]]
```

`text` can be several megabytes long.
