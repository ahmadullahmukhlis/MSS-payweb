import pytest
from datetime import datetime,timezone,timedelta
from pyweb.scheduler_calendar_exclusions import CalendarGuard
from pyweb.scheduler_blackout_policy import BlackoutGuard
BASE=datetime(2026,1,1,tzinfo=timezone.utc)
def at(h): return BASE+timedelta(hours=h)
def run(intervals=None,**kw):
    return BlackoutGuard(CalendarGuard(lambda:'ran',clock=lambda:at(1)),[(at(1),at(2))] if intervals is None else intervals,**kw)

def test_before():
    assert run().permits(at(0))

def test_inclusive_start():
    assert not run().permits(at(1))

def test_exclusive_end():
    assert run().permits(at(2))

def test_offset_normalized():
    assert not run().permits(at(1).astimezone(timezone(timedelta(hours=4))) )

def test_merged_overlap():
    assert run([(at(1),at(3)),(at(2),at(4))]).intervals==((at(1),at(4)),)

def test_reversed():
    with pytest.raises(ValueError): run([(at(2),at(1))])

def test_naive():
    with pytest.raises(ValueError): run().permits(datetime(2026,1,1))

def test_budget():
    with pytest.raises(ValueError): run([(at(1),at(2))]*2,maximum=1)

def test_callback_suppressed():
    assert run()() is None

def test_calendar_composition():
    g=BlackoutGuard(CalendarGuard(lambda:1,weekdays=[]),[])
    assert not g.permits(at(0))
