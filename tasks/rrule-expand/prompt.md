# Expand an iCalendar recurrence rule

Implement, in Python 3.12 with only the standard library (no `dateutil`, no `icalendar`):

```python
def expand(dtstart: str, rule: str, max_items: int = 1000) -> list[str]:
```

`dtstart` is a naive local date-time `"YYYY-MM-DDTHH:MM:SS"` (exactly that shape, a real
calendar date and time, year 0001-9999). `rule` is a recurrence rule in a subset of RFC 5545
`RRULE` syntax. Return the occurrences in increasing order, formatted like `dtstart`
(4-digit zero-padded year). There are no time zones and no DST: every day has 24 hours.

## Syntax

`rule` is one or more `NAME=VALUE` parts separated by `;`, in any order. Names and weekday codes
are uppercase. Each name may appear at most once. Lists are comma-separated, with no spaces and
no empty items; repeated values in a list are allowed and mean the same as one. Integers are
ASCII digits; where a value may be negative (marked *signed* below) it may also carry a leading
`+` or `-`; elsewhere a sign is an error.

| Part | Value |
|---|---|
| `FREQ` | required: `YEARLY`, `MONTHLY`, `WEEKLY` or `DAILY` |
| `INTERVAL` | integer >= 1, default 1 |
| `COUNT` | integer >= 1 |
| `UNTIL` | `YYYYMMDD` or `YYYYMMDDTHHMMSS` (a real date / time). Inclusive. A date-only `UNTIL` means up to and including 23:59:59 of that day. |
| `WKST` | weekday code, default `MO` |
| `BYMONTH` | list of 1..12 |
| `BYWEEKNO` | list of signed 1..53 |
| `BYYEARDAY` | list of signed 1..366 |
| `BYMONTHDAY` | list of signed 1..31 |
| `BYDAY` | list of `MO TU WE TH FR SA SU`, each optionally prefixed by a signed ordinal 1..53 (`-1FR`, `2TU`, `+3MO`) |
| `BYHOUR` | list of 0..23 |
| `BYMINUTE` | list of 0..59 |
| `BYSETPOS` | list of signed 1..366 |

Raise `ValueError` for anything malformed: a missing `FREQ`, an unknown or repeated name, a bad
value or range, a malformed `dtstart`, and also for these combinations:

* `COUNT` together with `UNTIL`;
* `BYWEEKNO` unless `FREQ=YEARLY`; `BYYEARDAY` with `MONTHLY` or `WEEKLY`; `BYMONTHDAY` with `WEEKLY`;
* a `BYDAY` entry with an ordinal unless `FREQ` is `MONTHLY` or `YEARLY`, or together with
  `BYMONTHDAY`, `BYYEARDAY` or `BYWEEKNO`.

## Semantics

**Periods.** The rule walks through periods, starting with the period that contains `dtstart`
and then every `INTERVAL`-th period after it: calendar years (`YEARLY`), calendar months
(`MONTHLY`), weeks (`WEEKLY`) or days (`DAILY`). A week is the 7 days starting on the `WKST`
weekday; the first week is the one containing `dtstart`'s date, even though it starts before it.

**Candidate days.** A day of the period is a candidate if it passes *every* `BY` filter present:

* `BYMONTH`: its month is listed.
* `BYWEEKNO` (`YEARLY` only): its week number is listed. Weeks start on `WKST`; week 1 of year Y
  is the first such week with at least 4 of its days in Y; the weeks between week 1 of Y and
  week 1 of Y+1 are weeks 1..N of Y (N is 52 or 53). A day's week number is taken in the year
  its week belongs to (so Dec 30 can be in week 1 and Jan 2 in week 52 or 53), and `-k` means
  week N+1-k of that year. The period is still the calendar year: a day is generated when the
  calendar year containing it is one of the rule's periods.
* `BYYEARDAY`: its day-of-year `d` (1-based) is listed, or `d - L - 1` is listed, where `L` is
  the length of its year (so `-1` is Dec 31 and `366` only exists in leap years).
* `BYMONTHDAY`: likewise with the day of month and the month length (`-1` is the last day).
* `BYDAY`: its weekday is listed without an ordinal, **or** it is the n-th such weekday as listed
  with an ordinal. `+n` counts from the start and `-n` from the end of the scope: the month for
  `MONTHLY`, the month for `YEARLY` when `BYMONTH` is present, and the whole year otherwise. So
  `FREQ=MONTHLY;BYDAY=1MO,FR` is the first Monday plus every Friday of each month.

A day that does not exist is never generated: there is no clamping (Jan 31 + 1 month is not
Feb 28; Feb 30 does not exist).

**Defaults from dtstart.** When none of `BYWEEKNO`, `BYYEARDAY`, `BYMONTHDAY`, `BYDAY` is
present: `YEARLY` acts as if `BYMONTHDAY=<dtstart day>` and, unless `BYMONTH` is present,
`BYMONTH=<dtstart month>`; `MONTHLY` acts as if `BYMONTHDAY=<dtstart day>`; `WEEKLY` acts as
if `BYDAY=<dtstart weekday>`; `DAILY` has no default.

**Times.** Each candidate day yields one date-time per combination of hour and minute: the hours
are the `BYHOUR` values (default: `dtstart`'s hour) and the minutes the `BYMINUTE` values
(default: `dtstart`'s minute). Seconds always equal `dtstart`'s seconds.

**BYSETPOS.** If present, the period's date-times are sorted and only the listed positions are
kept: `n` is the n-th (1-based) and `-n` the n-th from the end; positions beyond the set are
ignored, and a date-time picked twice is kept once. This is applied to the period's full set,
*before* anything earlier than `dtstart` is discarded.

**Output.** Date-times earlier than `dtstart` are discarded. `dtstart` itself is an occurrence
only if the rule generates it. Stop after `COUNT` occurrences, at the first occurrence later than
`UNTIL`, or after `max_items` occurrences, whichever comes first (`max_items <= 0` gives `[]`).
Periods after year 9999 do not exist, so a rule that can never produce anything (for example
`FREQ=YEARLY;BYMONTH=2;BYMONTHDAY=30`) must return the occurrences found so far (here `[]`) in
reasonable time instead of looping forever. Every test runs in well under a second with a
straightforward period-by-period implementation.

## Examples

```python
expand("2025-01-31T09:00:00", "FREQ=MONTHLY;COUNT=4")
# ['2025-01-31T09:00:00', '2025-03-31T09:00:00', '2025-05-31T09:00:00', '2025-07-31T09:00:00']

expand("2025-01-01T09:00:00", "FREQ=MONTHLY;BYDAY=MO,TU,WE,TH,FR;BYSETPOS=-1;COUNT=3")
# ['2025-01-31T09:00:00', '2025-02-28T09:00:00', '2025-03-31T09:00:00']

expand("2025-01-01T09:00:00", "FREQ=DAILY;UNTIL=20250103")
# ['2025-01-01T09:00:00', '2025-01-02T09:00:00', '2025-01-03T09:00:00']
```
