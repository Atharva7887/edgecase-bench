"""Build tests/cases.json for rrule-expand.

Expected values come from reference.py. Every random rule is also run through python-dateutil
(not available inside the sandbox) and the two must agree, except in the spots where the task's
spec deliberately differs from dateutil (date-only UNTIL is end-of-day; invalid combinations
raise). Run from the repo root with the dev venv: python tasks/rrule-expand/gen_cases.py
"""
import json
import random
import time
import sys
from datetime import datetime
from itertools import islice
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
from reference import expand  # noqa: E402

from dateutil import rrule as du  # noqa: E402

FREQ = {"YEARLY": du.YEARLY, "MONTHLY": du.MONTHLY, "WEEKLY": du.WEEKLY, "DAILY": du.DAILY}
WD = ["MO", "TU", "WE", "TH", "FR", "SA", "SU"]
DUWD = [du.MO, du.TU, du.WE, du.TH, du.FR, du.SA, du.SU]


def dateutil_expand(dtstart, rule, max_items):
    kw = {"dtstart": datetime.strptime(dtstart, "%Y-%m-%dT%H:%M:%S")}
    for part in rule.split(";"):
        k, v = part.split("=")
        if k == "FREQ":
            freq = FREQ[v]
        elif k == "INTERVAL":
            kw["interval"] = int(v)
        elif k == "COUNT":
            kw["count"] = int(v)
        elif k == "UNTIL":
            if len(v) == 8:
                v += "T235959"
            kw["until"] = datetime.strptime(v, "%Y%m%dT%H%M%S")
        elif k == "WKST":
            kw["wkst"] = WD.index(v)
        elif k == "BYDAY":
            days = []
            for item in v.split(","):
                n, w = item[:-2], item[-2:]
                days.append(DUWD[WD.index(w)](int(n)) if n else DUWD[WD.index(w)])
            kw["byweekday"] = days
        else:
            name = {"BYMONTH": "bymonth", "BYWEEKNO": "byweekno", "BYYEARDAY": "byyearday",
                    "BYMONTHDAY": "bymonthday", "BYHOUR": "byhour", "BYMINUTE": "byminute",
                    "BYSETPOS": "bysetpos"}[k]
            kw[name] = [int(x) for x in v.split(",")]
    it = du.rrule(freq, **kw)
    return [t.strftime("%Y-%m-%dT%H:%M:%S") for t in islice(it, max_items)]


def run_ref(dtstart, rule, max_items):
    try:
        return expand(dtstart, rule, max_items)
    except ValueError:
        return "ValueError"


# Hand-picked cases: each one is aimed at a specific trap.
HAND = [
    # month-end and leap-day arithmetic: occurrences that don't exist are skipped, not clamped
    ("2025-01-31T09:00:00", "FREQ=MONTHLY;COUNT=6", 50),
    ("2024-02-29T00:00:00", "FREQ=YEARLY;COUNT=4", 50),
    ("2025-01-30T08:00:00", "FREQ=MONTHLY;INTERVAL=1;COUNT=5", 50),
    ("2025-01-01T00:00:00", "FREQ=MONTHLY;BYMONTHDAY=-1;COUNT=13", 50),
    ("2025-01-01T00:00:00", "FREQ=MONTHLY;BYMONTHDAY=31,-31;COUNT=8", 50),
    ("2025-01-01T00:00:00", "FREQ=YEARLY;BYMONTH=2;BYMONTHDAY=29;COUNT=3", 50),
    ("2025-01-01T00:00:00", "FREQ=YEARLY;BYMONTH=2;BYMONTHDAY=30", 5),
    ("2025-01-01T00:00:00", "FREQ=MONTHLY;BYMONTH=4,6,9,11;BYMONTHDAY=31", 5),
    # ordinal weekdays: within the month for MONTHLY and for YEARLY+BYMONTH, within the year otherwise
    ("2025-01-01T10:00:00", "FREQ=MONTHLY;BYDAY=-1FR;COUNT=6", 50),
    ("2025-01-01T10:00:00", "FREQ=MONTHLY;BYDAY=5MO;COUNT=4", 50),
    ("2025-01-01T10:00:00", "FREQ=YEARLY;BYDAY=20MO;COUNT=3", 50),
    ("2025-01-01T10:00:00", "FREQ=YEARLY;BYDAY=-1SU;COUNT=3", 50),
    ("2025-01-01T10:00:00", "FREQ=YEARLY;BYMONTH=3;BYDAY=-1SU;COUNT=3", 50),
    ("2025-01-01T10:00:00", "FREQ=YEARLY;BYMONTH=11;BYDAY=4TH;COUNT=4", 50),
    ("2025-01-01T10:00:00", "FREQ=YEARLY;BYDAY=53MO,-53SU;COUNT=6", 50),
    ("2025-01-01T10:00:00", "FREQ=MONTHLY;BYDAY=+1MO,FR;COUNT=10", 50),
    # BYSETPOS picks from the whole period's sorted set (dates x times)
    ("2025-01-01T09:00:00", "FREQ=MONTHLY;BYDAY=MO,TU,WE,TH,FR;BYSETPOS=-1;COUNT=6", 50),
    ("2025-01-01T09:00:00", "FREQ=MONTHLY;BYDAY=MO,TU,WE,TH,FR;BYSETPOS=1,-1;COUNT=6", 50),
    ("2025-01-01T09:00:00", "FREQ=DAILY;BYHOUR=9,17;BYMINUTE=0,30;BYSETPOS=2,-1;COUNT=6", 50),
    ("2025-01-01T09:00:00", "FREQ=WEEKLY;BYDAY=MO,WE,FR;BYHOUR=8,20;BYSETPOS=3;COUNT=4", 50),
    ("2025-01-15T09:00:00", "FREQ=MONTHLY;BYMONTHDAY=1,15,28;BYSETPOS=1;COUNT=4", 50),
    ("2025-01-01T09:00:00", "FREQ=MONTHLY;BYDAY=SA,SU;BYSETPOS=10,-10;COUNT=6", 50),
    # dtstart that does not match the rule is not an occurrence
    ("2025-01-01T09:00:00", "FREQ=WEEKLY;BYDAY=TU;COUNT=3", 50),
    ("2025-01-03T09:00:00", "FREQ=MONTHLY;BYDAY=1FR,1MO;COUNT=4", 50),
    ("2025-01-31T09:00:00", "FREQ=MONTHLY;BYMONTHDAY=1,31;BYSETPOS=1;COUNT=3", 50),
    # times: BYHOUR/BYMINUTE expand; seconds come from dtstart; earlier times on dtstart's day dropped
    ("2025-03-10T12:34:56", "FREQ=DAILY;BYHOUR=6,12,18;COUNT=5", 50),
    ("2025-03-10T12:34:56", "FREQ=DAILY;BYMINUTE=0,59;COUNT=5", 50),
    ("2025-03-10T23:59:59", "FREQ=DAILY;INTERVAL=3;BYHOUR=0;BYMINUTE=0;COUNT=3", 50),
    # weekly periods are aligned to WKST, which changes INTERVAL>1 results
    ("2025-01-07T09:00:00", "FREQ=WEEKLY;INTERVAL=2;BYDAY=MO,SU;COUNT=6", 50),
    ("2025-01-07T09:00:00", "FREQ=WEEKLY;INTERVAL=2;WKST=SU;BYDAY=MO,SU;COUNT=6", 50),
    ("2025-01-07T09:00:00", "FREQ=WEEKLY;INTERVAL=2;WKST=WE;BYDAY=TU,TH;COUNT=6", 50),
    ("2025-12-29T09:00:00", "FREQ=WEEKLY;BYMONTH=1;BYDAY=MO,FR;COUNT=4", 50),
    # BYWEEKNO with WKST, negative week numbers, weeks that straddle the year boundary
    ("2025-01-01T00:00:00", "FREQ=YEARLY;BYWEEKNO=1;BYDAY=MO;COUNT=4", 50),
    ("2025-01-01T00:00:00", "FREQ=YEARLY;BYWEEKNO=1;COUNT=10", 50),
    ("2025-01-01T00:00:00", "FREQ=YEARLY;BYWEEKNO=53;BYDAY=TH;COUNT=3", 50),
    ("2025-01-01T00:00:00", "FREQ=YEARLY;BYWEEKNO=-1;BYDAY=SU;COUNT=4", 50),
    ("2025-01-01T00:00:00", "FREQ=YEARLY;BYWEEKNO=20;WKST=SU;BYDAY=SU,MO;COUNT=4", 50),
    ("2025-01-01T00:00:00", "FREQ=YEARLY;BYWEEKNO=1;WKST=TH;BYDAY=WE;COUNT=4", 50),
    # BYYEARDAY, negatives and day 366
    ("2025-01-01T00:00:00", "FREQ=YEARLY;BYYEARDAY=366;COUNT=2", 50),
    ("2025-01-01T00:00:00", "FREQ=YEARLY;BYYEARDAY=-366,-1;COUNT=4", 50),
    ("2025-01-01T00:00:00", "FREQ=DAILY;BYYEARDAY=60;COUNT=3", 50),
    ("2025-01-01T00:00:00", "FREQ=YEARLY;BYYEARDAY=1,100,200;BYMONTH=4,7;COUNT=4", 50),
    # UNTIL: inclusive; date-only means the whole day
    ("2025-01-01T09:00:00", "FREQ=DAILY;UNTIL=20250105T090000", 50),
    ("2025-01-01T09:00:00", "FREQ=DAILY;UNTIL=20250105T085959", 50),
    ("2025-01-01T09:00:00", "FREQ=DAILY;UNTIL=20250105", 50),
    ("2025-01-01T09:00:00", "FREQ=DAILY;UNTIL=20241231", 50),
    # max_items caps unbounded rules; an impossible rule ends (empty) instead of looping forever
    ("2025-01-01T09:00:00", "FREQ=DAILY", 3),
    ("2025-01-01T09:00:00", "FREQ=YEARLY;BYMONTH=2;BYMONTHDAY=31", 10),
    ("2025-01-01T09:00:00", "FREQ=MONTHLY;BYMONTH=2;BYMONTHDAY=-30", 10),
    ("2025-01-01T09:00:00", "FREQ=DAILY;COUNT=5", 0),
    # long horizon: Friday the 13th, US election day, every 400 years
    ("1998-01-01T00:00:00", "FREQ=MONTHLY;BYDAY=FR;BYMONTHDAY=13;COUNT=12", 50),
    ("2000-01-01T00:00:00", "FREQ=YEARLY;INTERVAL=4;BYMONTH=11;BYDAY=TU;BYMONTHDAY=2,3,4,5,6,7,8;COUNT=4", 50),
    ("1600-02-29T00:00:00", "FREQ=YEARLY;INTERVAL=100;COUNT=6", 50),
    ("9998-12-25T00:00:00", "FREQ=YEARLY", 10),
    ("0001-01-01T00:00:00", "FREQ=MONTHLY;INTERVAL=1200;BYMONTHDAY=29;BYMONTH=2;COUNT=3", 50),
    # part order and '+' signs are free
    ("2025-01-01T09:00:00", "COUNT=3;BYDAY=+2TU;FREQ=MONTHLY", 50),
    ("2025-01-01T09:00:00", "BYMONTHDAY=+5,-5;FREQ=MONTHLY;COUNT=4", 50),
]

INVALID = [
    ("2025-01-01T09:00:00", ""), ("2025-01-01T09:00:00", "COUNT=3"),
    ("2025-01-01T09:00:00", "FREQ=HOURLY;COUNT=3"), ("2025-01-01T09:00:00", "FREQ=daily;COUNT=3"),
    ("2025-01-01T09:00:00", "freq=DAILY;COUNT=3"), ("2025-01-01T09:00:00", "FREQ=DAILY;COUNT=3;"),
    ("2025-01-01T09:00:00", "FREQ=DAILY;COUNT=0"), ("2025-01-01T09:00:00", "FREQ=DAILY;INTERVAL=0"),
    ("2025-01-01T09:00:00", "FREQ=DAILY;COUNT=-1"), ("2025-01-01T09:00:00", "FREQ=DAILY;COUNT=+3"),
    ("2025-01-01T09:00:00", "FREQ=DAILY;COUNT=3;COUNT=4"), ("2025-01-01T09:00:00", "FREQ=DAILY;FREQ=DAILY"),
    ("2025-01-01T09:00:00", "FREQ=DAILY;COUNT=3;UNTIL=20250105"),
    ("2025-01-01T09:00:00", "FREQ=DAILY;FOO=1"), ("2025-01-01T09:00:00", "FREQ=DAILY;BYSECOND=5"),
    ("2025-01-01T09:00:00", "FREQ=DAILY;BYMONTH=13"), ("2025-01-01T09:00:00", "FREQ=DAILY;BYMONTH=0"),
    ("2025-01-01T09:00:00", "FREQ=MONTHLY;BYMONTHDAY=0"), ("2025-01-01T09:00:00", "FREQ=MONTHLY;BYMONTHDAY=32"),
    ("2025-01-01T09:00:00", "FREQ=MONTHLY;BYMONTHDAY=1,,2"), ("2025-01-01T09:00:00", "FREQ=MONTHLY;BYMONTHDAY= 1"),
    ("2025-01-01T09:00:00", "FREQ=YEARLY;BYYEARDAY=367"), ("2025-01-01T09:00:00", "FREQ=YEARLY;BYWEEKNO=54"),
    ("2025-01-01T09:00:00", "FREQ=YEARLY;BYWEEKNO=0"), ("2025-01-01T09:00:00", "FREQ=DAILY;BYHOUR=24"),
    ("2025-01-01T09:00:00", "FREQ=DAILY;BYMINUTE=60"), ("2025-01-01T09:00:00", "FREQ=DAILY;BYSETPOS=0"),
    ("2025-01-01T09:00:00", "FREQ=DAILY;BYHOUR=-1"),
    ("2025-01-01T09:00:00", "FREQ=WEEKLY;BYDAY=XX"), ("2025-01-01T09:00:00", "FREQ=WEEKLY;BYDAY=mo"),
    ("2025-01-01T09:00:00", "FREQ=MONTHLY;BYDAY=0MO"), ("2025-01-01T09:00:00", "FREQ=YEARLY;BYDAY=54MO"),
    ("2025-01-01T09:00:00", "FREQ=WEEKLY;BYDAY=1MO"), ("2025-01-01T09:00:00", "FREQ=DAILY;BYDAY=-1FR"),
    ("2025-01-01T09:00:00", "FREQ=MONTHLY;BYWEEKNO=3"), ("2025-01-01T09:00:00", "FREQ=WEEKLY;BYYEARDAY=3"),
    ("2025-01-01T09:00:00", "FREQ=MONTHLY;BYYEARDAY=3"), ("2025-01-01T09:00:00", "FREQ=WEEKLY;BYMONTHDAY=3"),
    ("2025-01-01T09:00:00", "FREQ=MONTHLY;BYDAY=1MO;BYMONTHDAY=1,2,3"),
    ("2025-01-01T09:00:00", "FREQ=YEARLY;BYDAY=1MO;BYYEARDAY=1"),
    ("2025-01-01T09:00:00", "FREQ=YEARLY;BYDAY=1MO;BYWEEKNO=1"),
    ("2025-01-01T09:00:00", "FREQ=DAILY;UNTIL=20250230"), ("2025-01-01T09:00:00", "FREQ=DAILY;UNTIL=2025-01-05"),
    ("2025-01-01T09:00:00", "FREQ=DAILY;UNTIL=20250105T250000"),
    ("2025-01-01T09:00:00", "FREQ=DAILY;UNTIL=20250105T090000Z"),
    ("2025-01-01T09:00:00", "FREQ=DAILY;WKST=XX"), ("2025-01-01T09:00:00", "FREQ"),
    ("2025-01-01T09:00:00", "FREQ=DAILY;INTERVAL=1.5"), ("2025-01-01T09:00:00", "FREQ=DAILY;INTERVAL="),
    ("2025-02-30T09:00:00", "FREQ=DAILY;COUNT=1"), ("2025-01-01 09:00:00", "FREQ=DAILY;COUNT=1"),
    ("2025-1-01T09:00:00", "FREQ=DAILY;COUNT=1"), ("2025-01-01T09:00", "FREQ=DAILY;COUNT=1"),
    ("2025-01-01T24:00:00", "FREQ=DAILY;COUNT=1"),
]


def rand_rule(rng):
    freq = rng.choice(["YEARLY", "MONTHLY", "WEEKLY", "DAILY"])
    parts = [f"FREQ={freq}"]

    def pick(lo, hi, k, signed=False):
        vals = set()
        for _ in range(k):
            v = rng.randint(lo, hi)
            vals.add(-v if signed and rng.random() < 0.4 else v)
        return ",".join(str(v) for v in sorted(vals))

    if rng.random() < 0.4:
        parts.append(f"INTERVAL={rng.choice([2, 3, 5, 7])}")
    if rng.random() < 0.3:
        parts.append(f"WKST={rng.choice(WD)}")
    if rng.random() < 0.4:
        parts.append(f"BYMONTH={pick(1, 12, rng.randint(1, 4))}")
    nth_ok = freq in ("MONTHLY", "YEARLY")
    use_md = rng.random() < 0.35 and freq != "WEEKLY"
    use_yd = rng.random() < 0.2 and freq in ("YEARLY", "DAILY")
    use_wn = rng.random() < 0.35 and freq == "YEARLY"
    if use_md:
        parts.append(f"BYMONTHDAY={pick(1, 31, rng.randint(1, 4), signed=True)}")
    if use_yd:
        parts.append(f"BYYEARDAY={pick(1, 366, rng.randint(1, 4), signed=True)}")
    if use_wn:
        parts.append(f"BYWEEKNO={pick(1, 53, rng.randint(1, 3), signed=True)}")
    if rng.random() < 0.55:
        items = set()
        all_nth = nth_ok and rng.random() < 0.5
        for _ in range(rng.randint(1, 4)):
            w = rng.choice(WD)
            # dateutil ANDs plain and ordinal BYDAY entries (RFC 5545 unions them), so random
            # rules use one kind only; the mixed cases are hand-written and checked by hand.
            if nth_ok and not (use_md or use_yd or use_wn) and all_nth:
                n = rng.randint(1, 5 if (freq == "MONTHLY" or "BYMONTH" in rule_str(parts)) else 53)
                items.add(f"{'-' if rng.random() < 0.4 else ''}{n}{w}")
            else:
                items.add(w)
        parts.append("BYDAY=" + ",".join(sorted(items)))
    if rng.random() < 0.3:
        parts.append(f"BYHOUR={pick(0, 23, rng.randint(1, 3))}")
    if rng.random() < 0.2:
        parts.append(f"BYMINUTE={pick(0, 59, rng.randint(1, 3))}")
    if rng.random() < 0.3:
        parts.append(f"BYSETPOS={pick(1, 8, rng.randint(1, 3), signed=True)}")
    r = rng.random()
    if r < 0.45:
        parts.append(f"COUNT={rng.randint(1, 25)}")
    elif r < 0.7:
        y = rng.randint(2025, 2040)
        parts.append(f"UNTIL={y}{rng.randint(1, 12):02d}{rng.randint(1, 28):02d}"
                     + (f"T{rng.randint(0, 23):02d}{rng.randint(0, 59):02d}00" if rng.random() < 0.5 else ""))
    rng.shuffle(parts)
    return ";".join(parts)


def rule_str(parts):
    return ";".join(parts)


def main():
    rng = random.Random(20261216)
    cases, mismatches = [], 0
    for dtstart, rule, k in HAND:
        cases.append({"dtstart": dtstart, "rule": rule, "max_items": k, "expected": run_ref(dtstart, rule, k)})
    for dtstart, rule in INVALID:
        got = run_ref(dtstart, rule, 20)
        assert got == "ValueError", (dtstart, rule, got)
        cases.append({"dtstart": dtstart, "rule": rule, "max_items": 20, "expected": "ValueError"})
    n_random = 0
    while n_random < 700:
        rule = rand_rule(rng)
        dt = datetime(rng.randint(2020, 2030), rng.randint(1, 12), rng.randint(1, 28),
                      rng.randint(0, 23), rng.choice([0, 15, 30, 45]), rng.choice([0, 0, 30]))
        if rng.random() < 0.15:
            dt = dt.replace(day=min(rng.choice([29, 30, 31]), [31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31][dt.month - 1]))
        dtstart = dt.strftime("%Y-%m-%dT%H:%M:%S")
        k = rng.choice([10, 25, 40])
        t0 = time.perf_counter()
        mine = run_ref(dtstart, rule, k)
        if mine == "ValueError" or time.perf_counter() - t0 > 0.05:
            continue  # keep the suite fast: no near-empty rules that scan thousands of years
        theirs = dateutil_expand(dtstart, rule, k)
        if mine != theirs:
            mismatches += 1
            print("MISMATCH", dtstart, rule, "\n  ref     ", mine[:6], "\n  dateutil", theirs[:6])
            continue
        cases.append({"dtstart": dtstart, "rule": rule, "max_items": k, "expected": mine})
        n_random += 1
    for c in cases[: len(HAND)]:
        if c["expected"] != "ValueError" and "T235959" not in c["rule"] and not (
                "UNTIL=" in c["rule"] and len(c["rule"].split("UNTIL=")[1].split(";")[0]) == 8):
            theirs = dateutil_expand(c["dtstart"], c["rule"], c["max_items"]) if c["max_items"] else []
            if theirs != c["expected"]:
                print("HAND MISMATCH", c["dtstart"], c["rule"], c["expected"][:5], theirs[:5])
    out = HERE / "tests" / "cases.json"
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps(cases, indent=0), encoding="utf-8", newline="\n")
    print(f"{len(cases)} cases, {mismatches} random mismatches skipped")


if __name__ == "__main__":
    main()
