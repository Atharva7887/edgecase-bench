import re

_VALID = re.compile(r"\d+\.\d+\.\d+(-[0-9A-Za-z.-]+)?(\+[0-9A-Za-z.-]+)?")


def _key(v):
    if not _VALID.fullmatch(v):
        raise ValueError(v)
    core = v.split("+")[0]
    main, _, pre = core.partition("-")
    nums = tuple(int(x) for x in main.split("."))
    # Pre-release identifiers compared as plain strings; release sorts after pre-release.
    return (nums, 1 if not pre else 0, pre.split(".") if pre else [])


def sort_versions(versions):
    return sorted(versions, key=_key)
