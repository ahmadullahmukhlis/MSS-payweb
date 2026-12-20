import pytest
from pyweb import scheduler_calendar_exclusions as m
from datetime import date,datetime,timezone
def guard():
    return m.CalendarGuard(lambda: "ran",zone="Asia/Kabul",weekdays=(0,1,2,3,4),excluded=(date(2026,12,21),))

def test_task_1():
    """Resolve local date across timezone boundary."""
    assert guard().local_date(datetime(2026,12,20,22,tzinfo=timezone.utc))==date(2026,12,21)

def test_task_2():
    """Evaluate calendar date directly."""
    assert not guard().permits_date(date(2026,12,21))

def test_task_3():
    """Explain calendar exclusion."""
    assert guard().denial_reasons(datetime(2026,12,21,tzinfo=timezone.utc))==("excluded_date",)

def test_task_4():
    """Find next permitted date."""
    assert guard().next_permitted_date(date(2026,12,18))==date(2026,12,22)

def test_task_5():
    """Find previous permitted date."""
    assert guard().previous_permitted_date(date(2026,12,22))==date(2026,12,18)

def test_task_6():
    """List permitted dates in bounded interval."""
    assert guard().permitted_dates(date(2026,12,18),date(2026,12,22))==(date(2026,12,18),date(2026,12,22))

def test_task_7():
    """List explicit exclusions within range."""
    assert guard().excluded_dates(date(2026,12,20),date(2026,12,22))==(date(2026,12,21),)

def test_task_8():
    """Derive guard with extra exclusions."""
    assert not guard().with_exclusions([date(2026,12,22)]).permits_date(date(2026,12,22))

def test_task_9():
    """Derive guard with replacement workweek."""
    assert guard().with_weekdays([5]).permits_date(date(2026,12,19))

def test_task_10():
    """Describe effective calendar settings."""
    assert guard().describe()=={"timezone":"Asia/Kabul","weekdays":[0,1,2,3,4],"excluded":["2026-12-21"]}
