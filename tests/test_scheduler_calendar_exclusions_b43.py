import pytest
from datetime import date,datetime,timezone
from pyweb.scheduler_calendar_exclusions import CalendarGuard
NOW=datetime(2026,12,19,22,tzinfo=timezone.utc)
def guard(**kw): return CalendarGuard(lambda:1,clock=lambda:NOW,**kw)

def test_default():
    assert guard()()==1

def test_weekday():
    assert guard(weekdays=[5])() ==1

def test_blocked_weekday():
    assert guard(weekdays=[0])() is None

def test_included_override():
    assert guard(weekdays=[],included=[date(2026,12,19)])()==1

def test_exclusion_priority():
    d=date(2026,12,19);assert guard(included=[d],excluded=[d])() is None

def test_timezone_date():
    assert guard(zone='Asia/Kabul',excluded=[date(2026,12,20)])() is None

def test_naive():
    with pytest.raises(ValueError): guard().permits(datetime(2026,12,19))

def test_invalid_date():
    with pytest.raises(ValueError): guard(excluded=['2026-12-19'])

def test_invalid_weekday():
    with pytest.raises(ValueError): guard(weekdays=[True])

def test_bounded_dates():
    with pytest.raises(ValueError): guard(included=[date(2026,12,19)]*3661)
