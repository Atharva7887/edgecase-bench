"""Build tests/cases.json for json-canonical.

Expected values come from reference.py. Every valid random document is also canonicalized by an
independent oracle, Node.js (JSON.parse + JSON.stringify with keys sorted by the default
UTF-16 sort), and the two must agree byte for byte. Run from the repo root:
python tasks/json-canonical/gen_cases.py   (needs `node` on PATH)
"""
import json
import random
import struct
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
from reference import canonicalize  # noqa: E402

# Node is used only for what it is the authority on: ECMAScript number formatting and the default
# (UTF-16 code unit) string sort. Parsing is done by Python's json module. (An earlier version
# had Node parse whole documents, but Node 24.19's JSON.parse returned a wrong key for one of
# them; see notes/node24-json-parse-key-repro.json, where the key "\t" comes back as "\\".)
NODE = r"""
const req = JSON.parse(require('fs').readFileSync(0, 'utf8'));
const nums = req.nums.map(s => JSON.stringify(Number(s)));
const sorted = req.keys.map(ks => ks.slice().sort());
process.stdout.write(JSON.stringify({nums, sorted}));
"""


def oracle(docs):
    """Independent canonicalization: Python json parse + Node number formatting and key sort."""
    parsed = [json.loads(d, object_pairs_hook=lambda kv: ("obj", kv)) for d in docs]
    nums, keys, objs = [], [], []

    def collect(v):
        if isinstance(v, tuple):
            objs.append(v)
            keys.append([k for k, _ in v[1]])
            for _, x in v[1]:
                collect(x)
        elif isinstance(v, list):
            for x in v:
                collect(x)
        elif isinstance(v, (int, float)) and not isinstance(v, bool):
            nums.append(repr(float(v)))

    for v in parsed:
        collect(v)
    # Python ints are exact here, so float() does the IEEE rounding (correctly rounded)
    payload = json.dumps({"nums": nums, "keys": keys})
    proc = subprocess.run(["node", "-e", NODE], input=payload, capture_output=True, text=True,
                          encoding="utf-8", check=True)
    res = json.loads(proc.stdout)
    num_map = dict(zip(nums, res["nums"]))
    key_map = {id(o): order for o, order in zip(objs, res["sorted"])}

    def emit(v):
        if isinstance(v, tuple):
            order = key_map[id(v)]
            members = dict(v[1])
            body = [json.dumps(k, ensure_ascii=False) + ":" + emit(members[k]) for k in order]
            return "{" + ",".join(body) + "}"
        if isinstance(v, list):
            return "[" + ",".join(emit(x) for x in v) + "]"
        if v is True:
            return "true"
        if v is False:
            return "false"
        if v is None:
            return "null"
        if isinstance(v, (int, float)):
            return num_map[repr(float(v))]
        return json.dumps(v, ensure_ascii=False)

    return [emit(v) for v in parsed]


KEYS = ["", "a", "A", "b", "aa", "ab", "a\u0000", "é", "é", "€", "퟿", "",
        "￯", "￿", "\U00010000", "\U0001F600", "\U0001F600a", "\U0010FFFF", "1", "10", "9",
        " ", "\x7f", "\"", "\\", "/", "\t", "key", "Key", "kéy", "日本"]
STR_CHARS = ["a", "z", " ", "\"", "\\", "/", "\b", "\f", "\n", "\r", "\t", "\x00", "\x01", "\x1f", "\x7f",
             "\u0080", "é", " ", " ", "﻿", "￿", "\U0001F600", "\U00010000",
             "\U0010FFFF", "́", "<", ">", "&", "'"]


def rand_double(rng):
    r = rng.random()
    if r < 0.2:
        return float(rng.randint(-10**6, 10**6))
    if r < 0.3:
        return rng.choice([0.0, -0.0, 0.1, 0.2, 0.3, 1e21, 1e20, 1e-6, 1e-7, 9007199254740992.0,
                           9007199254740993.0, 5e-324, 2.2250738585072014e-308, 1.7976931348623157e308,
                           123456789012345680000.0, 1e22, 0.000001234, 1.5e-7, 100.0, 4.35])
    if r < 0.6:
        return rng.uniform(-1, 1) * 10 ** rng.randint(-30, 30)
    # random bit patterns (finite only)
    while True:
        x = struct.unpack("<d", struct.pack("<Q", rng.getrandbits(64)))[0]
        if x == x and x not in (float("inf"), float("-inf")):
            return x


def number_text(x, rng):
    """A random but exact-enough textual spelling of x (round-trips to x)."""
    r = repr(x)
    if r in ("-0.0", "0.0") and rng.random() < 0.5:
        return rng.choice(["0", "-0", "0.000", "-0e5", "0E-7"]) if r == "0.0" else "-0.0"
    if "e" in r or "E" in r:
        mant, exp = r.split("e")
    else:
        mant, exp = r, "0"
    if mant.endswith(".0"):
        mant = mant[:-2]
    exp = int(exp)
    choice = rng.random()
    if choice < 0.3 and "." not in mant and -15 < exp < 15:
        neg = mant.startswith("-")
        digits = mant.lstrip("-")
        if exp >= 0:
            s = digits + "0" * exp
        else:
            s = "0." + "0" * (-exp - len(digits)) + digits if len(digits) <= -exp else digits[:exp] + "." + digits[exp:]
        return ("-" if neg else "") + s
    if choice < 0.6:
        e = rng.choice(["e", "E"])
        sign = rng.choice(["", "+"]) if exp >= 0 else "-"
        return f"{mant}{e}{sign}{abs(exp):0{rng.randint(1, 3)}d}"
    if choice < 0.8:
        # trailing zeros in the fraction and a compensating exponent
        if "." not in mant:
            mant += ".0"
        return f"{mant}{'0' * rng.randint(1, 5)}e{exp}"
    return f"{mant}e{exp}" if exp else mant


def rand_value(rng, depth):
    r = rng.random()
    if depth > 0 and r < 0.25:
        return [rand_value(rng, depth - 1) for _ in range(rng.randint(0, 5))]
    if depth > 0 and r < 0.5:
        keys = rng.sample(KEYS, rng.randint(0, 6))
        return {k: rand_value(rng, depth - 1) for k in keys}
    if r < 0.75:
        return rand_double(rng)
    if r < 0.92:
        return "".join(rng.choice(STR_CHARS) for _ in range(rng.randint(0, 8)))
    return rng.choice([True, False, None])


def ws(rng):
    return "".join(rng.choice(" \t\n\r") for _ in range(rng.choice([0, 0, 0, 1, 2])))


def str_text(s, rng):
    out = ['"']
    for ch in s:
        cp = ord(ch)
        must = ch in '"\\' or cp < 0x20
        if must or rng.random() < 0.2:
            short = {'"': '\\"', "\\": "\\\\", "/": "\\/", "\b": "\\b", "\f": "\\f", "\n": "\\n",
                     "\r": "\\r", "\t": "\\t"}
            if ch in short and rng.random() < 0.7:
                out.append(short[ch])
            elif cp > 0xFFFF:
                hi, lo = 0xD800 + ((cp - 0x10000) >> 10), 0xDC00 + ((cp - 0x10000) & 0x3FF)
                fmt = "\\u%04X" if rng.random() < 0.5 else "\\u%04x"
                out.append(fmt % hi + fmt % lo)
            else:
                out.append(("\\u%04X" if rng.random() < 0.5 else "\\u%04x") % cp)
        else:
            out.append(ch)
    out.append('"')
    return "".join(out)


def to_text(v, rng):
    if isinstance(v, list):
        return "[" + ws(rng) + ("," + ws(rng)).join(to_text(x, rng) + ws(rng) for x in v) + "]"
    if isinstance(v, dict):
        items = list(v.items())
        rng.shuffle(items)
        return "{" + ws(rng) + ("," + ws(rng)).join(
            str_text(k, rng) + ws(rng) + ":" + ws(rng) + to_text(x, rng) + ws(rng) for k, x in items) + "}"
    if v is True:
        return "true"
    if v is False:
        return "false"
    if v is None:
        return "null"
    if isinstance(v, float):
        return number_text(v, rng)
    return str_text(v, rng)


HAND_VALID = [
    '{"b": [1E2, -0, 1e-7], "a": "\\u00e9\\u001F"}',
    '{"\\ue000": 1, "\\ud83d\\ude00": 2}',
    '[0.1, 9007199254740993, 1e21, 1e20]',
    '12345678901234567890', '-12345678901234567890', '0.1e1', '1E-0', '-0.0e-0', '1e-400', '-1e-400',
    '2.4703282292062327e-324', '2.4703282292062328e-324', '4.9406564584124654e-324',
    '1.7976931348623158e308', '1.7976931348623157e308',
    '9007199254740993', '9007199254740995', '0.30000000000000004', '1e-6', '1e-7', '0.0000012345',
    '123456789012345678901', '1000000000000000000000', '999999999999999999999', '1.5e300', '1E+2',
    '[]', '{}', '[[]]', '[{}]', '""', '" "', '"\\/"', '"/"', '"\\u2028\\u2029"', '"\\u007f"', '"\\u007F"',
    '"\\u0000"', '"\\b\\f\\n\\r\\t\\u000b\\u001F"', '"\\ud800\\udc00"', '"\\uDBFF\\uDFFF"',
    '"\U0001F600"', '"\\uFEFF"', '{"a":{"b":{"c":[1,{"d":null}]}}}',
    '{"\\u00e9":1,"e\\u0301":2,"z":3,"\\u20ac":4,"\\uffff":5,"\\ud800\\udc00":6}',
    '{"":0," ":1,"a":2,"a\\u0000":3,"aa":4}', '{"10":1,"9":2,"1":3}',
    ' \t\r\n[ 1 , 2 ]\r\n ', 'true', 'false', 'null', '-0', '0', '1.0', '100e-2',
]

HAND_INVALID = [
    '', ' ', 'NaN', 'Infinity', '-Infinity', '[NaN]', '1e400', '-1e400', '1.8e308', '[1,]', '{"a":1,}',
    '[1 2]', '{"a" 1}', '{"a":}', '{a:1}', "{'a':1}", '[1,,2]', '01', '-01', '+1', '.5', '1.', '1.e5', '-',
    '0x10', '1e', '1e+', '--1', 'tru', 'True', 'nul', '[1]x', '[1]]', '{"a":1}}', '"abc', '"\\x"',
    '"\\u12"', '"\\u12G4"', '"\\U0041"', '"a\tb"', '"a\nb"', '"\x00"', '"\x1f"', '"\\ud800"', '"\\udc00"',
    '"\\ud800\\u0041"', '"\\ud800x"', '"\\udc00\\ud800"', '"\\ud800\\ud800"', '{"\\ud800":1}',
    '"\ud800"', '{"a":1,"a":2}', '{"a":1,"\\u0061":2}', '{"\\ud83d\\ude00":1,"\U0001F600":2}',
    '{"a":{"b":1,"b":1}}', ' 1', '1 ', '﻿1', '[', '{', ']', '}', '[1,[2,]]',
    '/*c*/1', '1//c', '"\\a"', '"\\\'"',
]


def main():
    rng = random.Random(20261216)
    docs = [to_text(rand_value(rng, rng.randint(0, 5)), rng) for _ in range(700)]
    docs += [to_text(rand_double(rng), rng) for _ in range(400)]
    valid = HAND_VALID + docs
    mine = []
    for d in valid:
        mine.append(canonicalize(d))
    theirs = oracle(valid)
    bad = [(d, m, t) for d, m, t in zip(valid, mine, theirs) if m != t]
    for d, m, t in bad[:10]:
        print("MISMATCH", ascii(d)[:120], "\n  ref ", ascii(m)[:120], "\n  oracle", ascii(t)[:120])
    assert not bad, f"{len(bad)} disagreements with oracle"
    cases = [{"input": d, "expected": m} for d, m in zip(valid, mine)]
    for d in HAND_INVALID:
        try:
            canonicalize(d)
        except ValueError:
            cases.append({"input": d, "expected": "ValueError"})
        else:
            raise AssertionError(f"reference accepted {d!r}")
    out = HERE / "tests" / "cases.json"
    out.parent.mkdir(exist_ok=True)
    # ensure_ascii keeps lone surrogates and odd characters safe in the file itself
    out.write_text(json.dumps(cases, ensure_ascii=True, indent=0), encoding="utf-8", newline="\n")
    print(f"{len(cases)} cases, all valid ones agree with oracle")


if __name__ == "__main__":
    main()
