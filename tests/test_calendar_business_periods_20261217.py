import pytest
from pyweb import calendar_periods as m
from datetime import date

def test_task_1():
    """Check workweek and holidays."""
    assert not m.is_business_day(date(2026,12,18),weekdays=(5,6,0,1,2,3))

def test_task_2():
    """Find next working day."""
    assert m.next_business_day(date(2026,12,18))==date(2026,12,21)

def test_task_3():
    """Find previous working day."""
    assert m.previous_business_day(date(2026,12,21))==date(2026,12,18)

def test_task_4():
    """Shift by signed working-day count."""
    assert m.shift_business_days(date(2026,12,21),-2)==date(2026,12,17)

def test_task_5():
    """Count business days inclusive."""
    assert m.business_day_count(date(2026,12,18),date(2026,12,21))==2

def test_task_6():
    """Calculate fiscal year start."""
    assert m.fiscal_year_start(date(2026,2,1),4)==date(2025,4,1)

def test_task_7():
    """Calculate fiscal year end."""
    assert m.fiscal_year_end(date(2026,2,1),4)==date(2026,3,31)

def test_task_8():
    """Determine fiscal quarter."""
    assert m.fiscal_quarter(date(2026,2,1),4)==4

def test_task_9():
    """Calculate fiscal quarter boundaries."""
    assert m.fiscal_quarter_bounds(date(2026,2,1),4)==(date(2026,1,1),date(2026,3,31))

def test_task_10():
    """Split date range by month."""
    assert list(m.month_ranges(date(2026,1,30),date(2026,2,2)))==[(date(2026,1,30),date(2026,1,31)),(date(2026,2,1),date(2026,2,2))]
