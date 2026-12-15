"""Pull the solution code out of a model's reply."""

from __future__ import annotations

import re

_FENCE = re.compile(r"^```[ \t]*([^\n`]*)\n(.*?)^```[ \t]*$", re.S | re.M)
_OPEN_FENCE = re.compile(r"^```[ \t]*([^\n`]*)\n(.*)\Z", re.S | re.M)

ALIASES = {
    "python": {"python", "py", "python3"},
    "cpp": {"cpp", "c++", "cc", "cxx", "hpp", "h"},
}


def extract_code(text: str, language: str) -> str | None:
    """Return the most likely solution block for ``language``, or None.

    Preference: the longest block tagged with the language, then the longest untagged
    block. A reply cut off inside an opening fence (no closing fence) still yields its body.
    """
    blocks = [(tag.strip().lower(), body) for tag, body in _FENCE.findall(text)]
    if not blocks:
        tail = _OPEN_FENCE.search(text)
        if tail:
            blocks = [(tail.group(1).strip().lower(), tail.group(2))]
    tagged = [body for tag, body in blocks if tag in ALIASES[language]]
    untagged = [body for tag, body in blocks if not tag]
    for group in (tagged, untagged):
        if group:
            code = max(group, key=len)
            return code if code.strip() else None
    return None
