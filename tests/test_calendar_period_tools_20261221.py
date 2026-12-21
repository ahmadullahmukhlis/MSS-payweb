from datetime import date, datetime

import pytest

from pyweb import calendar_periods as periods


def test_add_years():
    assert periods.add_years(date(2024, 2, 29), 1) == date(2025, 2, 28)
    with pytest.raises(TypeError):
        periods.add_years(date(2024, 1, 1), True)


def test_is_weekend():
    assert periods.is_weekend(date(2026, 12, 18), (4, 5))
    assert not periods.is_weekend(date(2026, 12, 18))
    with pytest.raises(ValueError):
        periods.is_weekend(date(2026, 12, 18), (7,))


def test_day_of_year():
    assert periods.day_of_year(date(2024, 12, 31)) == 366
    with pytest.raises(TypeError):
        periods.day_of_year(datetime(2024, 1, 1))


def test_days_in_month():
    assert periods.days_in_month(date(2024, 2, 1)) == 29
    assert periods.days_in_month(date(2025, 2, 1)) == 28


def test_days_in_year():
    assert periods.days_in_year(date(2000, 1, 1)) == 366
    assert periods.days_in_year(date(1900, 1, 1)) == 365


def test_iso_week_bounds():
    assert periods.iso_week_bounds(2020, 53) == (date(2020, 12, 28), date(2021, 1, 3))
    with pytest.raises(ValueError):
        periods.iso_week_bounds(2021, 53)


def test_calendar_month_difference():
    a, b = date(2025, 12, 31), date(2026, 2, 1)
    assert periods.calendar_month_difference(a, b) == 2
    assert periods.calendar_month_difference(b, a) == -2


def test_week_of_month():
    day = date(2026, 2, 1)
    assert periods.week_of_month(day) == 1
    assert periods.week_of_month(date(2026, 2, 2)) == 2
    assert periods.week_of_month(date(2026, 2, 2), 6) == 1


def test_week_ranges():
    assert list(periods.week_ranges(date(2026, 12, 20), date(2026, 12, 22))) == [
        (date(2026, 12, 20), date(2026, 12, 20)),
        (date(2026, 12, 21), date(2026, 12, 22)),
    ]
    with pytest.raises(ValueError):
        list(periods.week_ranges(date(2026, 12, 22), date(2026, 12, 20)))


def test_year_ranges():
    assert list(periods.year_ranges(date(2025, 12, 31), date(2026, 1, 2))) == [
        (date(2025, 12, 31), date(2025, 12, 31)),
        (date(2026, 1, 1), date(2026, 1, 2)),
    ]
    assert list(periods.year_ranges(date.max, date.max)) == [(date.max, date.max)]
