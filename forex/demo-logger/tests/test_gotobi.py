import datetime as dt

import pytest

from fixbot.gotobi import gotobi_days, is_gotobi, next_gotobi, tokyo_business

D = dt.date


# Hand-checked against the rule in lab/searchA/FINDINGS.md section 4 (and the Japanese holiday calendar).
@pytest.mark.parametrize("nominal,expected", [
    (D(2026, 5, 5), D(2026, 5, 1)),     # Golden Week: 5 holiday, 4 holiday, 3 Sun (+6 substitute), 2 Sat
    (D(2026, 9, 20), D(2026, 9, 18)),   # Sunday
    (D(2026, 12, 5), D(2026, 12, 4)),   # Saturday
    (D(2026, 12, 20), D(2026, 12, 18)), # Sunday
    (D(2026, 12, 30), D(2026, 12, 30)), # Wednesday: 30 Dec is a business day
    (D(2027, 1, 10), D(2027, 1, 8)),    # Sunday
    (D(2027, 1, 30), D(2027, 1, 29)),   # Saturday
    (D(2027, 2, 28), D(2027, 2, 26)),   # end of February replaces the 30th; Sunday
    (D(2027, 3, 20), D(2027, 3, 19)),   # Saturday
    (D(2027, 5, 5), D(2027, 4, 30)),    # 5,4,3 holidays, 2 Sun, 1 Sat
    (D(2028, 2, 29), D(2028, 2, 29)),   # leap year end of February, Tuesday
    (D(2028, 3, 20), D(2028, 3, 17)),   # Vernal Equinox Day (Mon), Sun, Sat
    (D(2028, 5, 5), D(2028, 5, 2)),     # 5,4,3 holidays
    (D(2028, 7, 15), D(2028, 7, 14)),   # Saturday
    (D(2025, 1, 5), D(2024, 12, 30)),   # year-end: Sun, Sat, 3/2/1 Jan and 31 Dec excluded
])
def test_shifts(nominal, expected):
    assert expected in gotobi_days(nominal.year) | gotobi_days(nominal.year - 1) | gotobi_days(nominal.year + 1)
    assert is_gotobi(expected)
    if nominal != expected:
        assert not tokyo_business(nominal)


def test_year_end_window_never_gotobi():
    for y in (2026, 2027, 2028):
        for d in (D(y, 12, 31), D(y, 1, 1), D(y, 1, 2), D(y, 1, 3)):
            assert not is_gotobi(d)


def test_counts_and_weekdays():
    for y in (2026, 2027, 2028):
        days = gotobi_days(y)
        assert 68 <= len(days) <= 72
        assert all(d.weekday() < 5 and tokyo_business(d) for d in days)


def test_today_and_next():
    assert is_gotobi(D(2026, 12, 18))
    assert not is_gotobi(D(2026, 12, 17))
    assert next_gotobi(D(2026, 12, 19)) == D(2026, 12, 25)
    assert next_gotobi(D(2026, 12, 26)) == D(2026, 12, 30)
    assert next_gotobi(D(2026, 12, 31)) == D(2027, 1, 5)
