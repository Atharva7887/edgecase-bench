"""Plausible but wrong: date-only UNTIL means midnight, BYSETPOS runs after the dtstart cut,
and weeks always start on Monday."""
import calendar
import re
from datetime import date, datetime, time, timedelta

_WD = {"MO": 0, "TU": 1, "WE": 2, "TH": 3, "FR": 4, "SA": 5, "SU": 6}
_FREQS = ("YEARLY", "MONTHLY", "WEEKLY", "DAILY")
_MAXDAY = date(9999, 12, 31)


def _num(text, lo, hi, signed):
    if not re.fullmatch(r"[+-]?[0-9]+" if signed else r"[0-9]+", text):
        raise ValueError(f"bad number {text!r}")
    v = int(text)
    if not (lo <= abs(v) <= hi) if signed else not (lo <= v <= hi):
        raise ValueError(f"number out of range {text!r}")
    return v


def _list(text, lo, hi, signed):
    return {_num(item, lo, hi, signed) for item in text.split(",")}


def _parse_until(text):
    m = re.fullmatch(r"(\d{4})(\d{2})(\d{2})(?:T(\d{2})(\d{2})(\d{2}))?", text)
    if not m:
        raise ValueError("bad UNTIL")
    y, mo, d = int(m[1]), int(m[2]), int(m[3])
    if m[4] is None:
        return datetime(y, mo, d)
    return datetime(y, mo, d, int(m[4]), int(m[5]), int(m[6]))


def _parse_rule(rule):
    if not isinstance(rule, str) or rule == "":
        raise ValueError("empty rule")
    parts = {}
    for part in rule.split(";"):
        name, sep, value = part.partition("=")
        if not sep or value == "" or name in parts:
            raise ValueError(f"bad part {part!r}")
        parts[name] = value
    r = {}
    for name, value in parts.items():
        if name == "FREQ":
            if value not in _FREQS:
                raise ValueError("bad FREQ")
            r[name] = value
        elif name == "INTERVAL":
            r[name] = _num(value, 1, 10**18, False)
        elif name == "COUNT":
            r[name] = _num(value, 1, 10**18, False)
        elif name == "UNTIL":
            r[name] = _parse_until(value)
        elif name == "WKST":
            if value not in _WD:
                raise ValueError("bad WKST")
            r[name] = _WD[value]
        elif name == "BYMONTH":
            r[name] = _list(value, 1, 12, False)
        elif name == "BYWEEKNO":
            r[name] = _list(value, 1, 53, True)
        elif name == "BYYEARDAY":
            r[name] = _list(value, 1, 366, True)
        elif name == "BYMONTHDAY":
            r[name] = _list(value, 1, 31, True)
        elif name == "BYHOUR":
            r[name] = _list(value, 0, 23, False)
        elif name == "BYMINUTE":
            r[name] = _list(value, 0, 59, False)
        elif name == "BYSETPOS":
            r[name] = _list(value, 1, 366, True)
        elif name == "BYDAY":
            plain, nth = set(), set()
            for item in value.split(","):
                m = re.fullmatch(r"([+-]?[0-9]+)?(MO|TU|WE|TH|FR|SA|SU)", item)
                if not m:
                    raise ValueError("bad BYDAY")
                if m[1] is None:
                    plain.add(_WD[m[2]])
                else:
                    nth.add((_num(m[1], 1, 53, True), _WD[m[2]]))
            r[name] = (plain, nth)
        else:
            raise ValueError(f"unknown part {name!r}")
    if "FREQ" not in r:
        raise ValueError("FREQ is required")
    return r


def _first_week_start(year, wkst):
    """Ordinal (proleptic Gregorian day number) of the first day of week 1 of `year`."""
    if year < 1:
        jan1 = 1 - 366  # proleptic year 0 is a leap year
    elif year > 9999:
        jan1 = date(9999, 12, 31).toordinal() + 1
    else:
        jan1 = date(year, 1, 1).toordinal()
    off = (jan1 - 1 - wkst) % 7  # ordinal 1 (0001-01-01) is a Monday
    return jan1 - off + (7 if off >= 4 else 0)


def _week_matches(d, wkst, weeknos):
    o, y = d.toordinal(), d.year
    if o < _first_week_start(y, wkst):
        y -= 1
    elif o >= _first_week_start(y + 1, wkst):
        y += 1
    ws = _first_week_start(y, wkst)
    nweeks = (_first_week_start(y + 1, wkst) - ws) // 7
    w = (o - ws) // 7 + 1
    return w in weeknos or w - nweeks - 1 in weeknos


def _nth_matches(d, nth, scope):
    if scope == "month":
        pos, length = d.day, calendar.monthrange(d.year, d.month)[1]
    else:
        pos, length = d.timetuple().tm_yday, 365 + calendar.isleap(d.year)
    fwd, back = (pos - 1) // 7 + 1, -((length - pos) // 7 + 1)
    wd = d.weekday()
    return (fwd, wd) in nth or (back, wd) in nth


def expand(dtstart, rule, max_items=1000):
    try:
        start = datetime.strptime(dtstart, "%Y-%m-%dT%H:%M:%S")
    except (TypeError, ValueError):
        raise ValueError("bad dtstart") from None
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}", dtstart):
        raise ValueError("bad dtstart")
    r = _parse_rule(rule)
    freq = r["FREQ"]
    interval = r.get("INTERVAL", 1)
    count, until = r.get("COUNT"), r.get("UNTIL")
    wkst = r.get("WKST", 0)
    bymonth, byweekno = r.get("BYMONTH"), r.get("BYWEEKNO")
    byyearday, bymonthday = r.get("BYYEARDAY"), r.get("BYMONTHDAY")
    plain, nth = r.get("BYDAY", (set(), set()))
    has_byday = "BYDAY" in r
    bysetpos = r.get("BYSETPOS")

    if count is not None and until is not None:
        raise ValueError("COUNT and UNTIL together")
    if byweekno and freq != "YEARLY":
        raise ValueError("BYWEEKNO needs YEARLY")
    if byyearday and freq in ("MONTHLY", "WEEKLY"):
        raise ValueError("BYYEARDAY not allowed here")
    if bymonthday and freq == "WEEKLY":
        raise ValueError("BYMONTHDAY not allowed with WEEKLY")
    if nth and freq not in ("MONTHLY", "YEARLY"):
        raise ValueError("ordinal BYDAY needs MONTHLY or YEARLY")
    if nth and (bymonthday or byyearday or byweekno):
        raise ValueError("ordinal BYDAY cannot combine with BYMONTHDAY/BYYEARDAY/BYWEEKNO")

    if not (byweekno or byyearday or bymonthday or has_byday):
        if freq == "YEARLY":
            bymonth = bymonth or {start.month}
            bymonthday = {start.day}
        elif freq == "MONTHLY":
            bymonthday = {start.day}
        elif freq == "WEEKLY":
            plain, has_byday = {start.weekday()}, True
    hours = sorted(r.get("BYHOUR") or {start.hour})
    minutes = sorted(r.get("BYMINUTE") or {start.minute})
    nth_scope = "month" if (freq == "MONTHLY" or bymonth) else "year"

    def keep(d):
        if bymonth and d.month not in bymonth:
            return False
        if byweekno and not _week_matches(d, wkst, byweekno):
            return False
        if byyearday:
            doy, n = d.timetuple().tm_yday, 365 + calendar.isleap(d.year)
            if doy not in byyearday and doy - n - 1 not in byyearday:
                return False
        if bymonthday:
            dim = calendar.monthrange(d.year, d.month)[1]
            if d.day not in bymonthday and d.day - dim - 1 not in bymonthday:
                return False
        if has_byday and d.weekday() not in plain and not (nth and _nth_matches(d, nth, nth_scope)):
            return False
        return True

    def periods():
        if freq == "YEARLY":
            y = start.year
            months = sorted(bymonth) if bymonth else range(1, 13)
            while y <= 9999:
                yield [date(y, m, i) for m in months for i in range(1, calendar.monthrange(y, m)[1] + 1)]
                y += interval
        elif freq == "MONTHLY":
            k = start.year * 12 + start.month - 1
            while k // 12 <= 9999:
                y, m = divmod(k, 12)
                yield [date(y, m + 1, i) for i in range(1, calendar.monthrange(y, m + 1)[1] + 1)]
                k += interval
        elif freq == "WEEKLY":
            ws = start.date() - timedelta(days=start.weekday())
            while ws <= _MAXDAY:
                yield [ws + timedelta(days=i) for i in range(7) if (ws - _MAXDAY).days + i <= 0]
                try:
                    ws += timedelta(days=7 * interval)
                except OverflowError:
                    return
        else:
            d = start.date()
            while True:
                yield [d]
                try:
                    d += timedelta(days=interval)
                except OverflowError:
                    return

    out = []
    if max_items <= 0:
        return out
    for days in periods():
        if until is not None and days and days[0] > until.date():
            return out
        stamps = [datetime.combine(d, time(h, mi, start.second))
                  for d in days if keep(d) for h in hours for mi in minutes]
        stamps = [t for t in stamps if t >= start]
        if bysetpos and stamps:
            n = len(stamps)
            idx = sorted({p - 1 if p > 0 else n + p for p in bysetpos if -n <= p <= n and p != 0})
            stamps = [stamps[i] for i in idx]
        for t in stamps:
            if t < start:
                continue
            if until is not None and t > until:
                return out
            out.append(f"{t.year:04d}-{t.month:02d}-{t.day:02d}T{t.hour:02d}:{t.minute:02d}:{t.second:02d}")
            if len(out) == max_items or (count is not None and len(out) == count):
                return out
    return out
