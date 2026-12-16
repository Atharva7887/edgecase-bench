"""Plausible but wrong: lean on the json module."""
import json


def canonicalize(text: str) -> str:
    value = json.loads(text)
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
