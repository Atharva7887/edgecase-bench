import re

_NUM = re.compile(r"0|[1-9][0-9]*")
_IDENT = re.compile(r"[0-9A-Za-z-]+")


def _key(version):
    if not isinstance(version, str):
        raise ValueError(f"not a string: {version!r}")
    rest, plus, build = version.partition("+")
    if plus and (not build or not all(_IDENT.fullmatch(p) for p in build.split("."))):
        raise ValueError(f"invalid build metadata: {version!r}")
    core, dash, pre = rest.partition("-")
    parts = core.split(".")
    if len(parts) != 3 or not all(_NUM.fullmatch(p) for p in parts):
        raise ValueError(f"invalid version core: {version!r}")
    if not dash:
        pre_key = (1,)
    else:
        if not pre:
            raise ValueError(f"empty pre-release: {version!r}")
        idents = []
        for ident in pre.split("."):
            if not _IDENT.fullmatch(ident):
                raise ValueError(f"invalid pre-release identifier in {version!r}")
            if ident.isdigit():
                if not _NUM.fullmatch(ident):
                    raise ValueError(f"leading zero in numeric identifier: {version!r}")
                idents.append((0, int(ident), ""))
            else:
                idents.append((1, 0, ident))
        pre_key = (0, tuple(idents))
    return (tuple(int(p) for p in parts), pre_key)


def sort_versions(versions):
    keyed = [(_key(v), i, v) for i, v in enumerate(versions)]
    keyed.sort(key=lambda t: (t[0], t[1]))
    return [v for _, _, v in keyed]
