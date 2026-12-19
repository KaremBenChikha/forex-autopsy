"""Tokyo gotobi calendar, same rule as lab/searchA/lib.py (gotobi_days), without pandas.

Days 5, 10, 15, 20, 25, 30 (the last day of the month when the month is shorter than 30 days, i.e. February),
moved to the previous Tokyo business day when they fall on a weekend, a Japanese public holiday or 31 Dec to 3 Jan.
"""
import calendar
import datetime as dt

import holidays

_JP = holidays.Japan(years=range(2020, 2036))


def tokyo_business(d: dt.date) -> bool:
    if d.weekday() >= 5 or d in _JP:
        return False
    if (d.month == 12 and d.day == 31) or (d.month == 1 and d.day <= 3):
        return False
    return True


def gotobi_days(year: int) -> set:
    out = set()
    for m in range(1, 13):
        last = calendar.monthrange(year, m)[1]
        for dd in ([5, 10, 15, 20, 25, 30] if last >= 30 else [5, 10, 15, 20, 25, last]):
            d = dt.date(year, m, dd)
            while not tokyo_business(d):
                d -= dt.timedelta(days=1)
            out.add(d)
    return out


def is_gotobi(d: dt.date) -> bool:
    # a shifted day can land in the previous year (5 Jan -> 30 Dec), so look at both years
    return d in gotobi_days(d.year) or d in gotobi_days(d.year + 1)


def next_gotobi(after: dt.date) -> dt.date:
    d = after
    while not is_gotobi(d):
        d += dt.timedelta(days=1)
    return d
