import pytest
from datetime import datetime,time,timezone
from itertools import repeat
from pyweb.scheduler_timezone_window import ExecutionWindow
def w(**kw):return ExecutionWindow('UTC',time(22),time(2),**kw)
def stamp(day,h):return datetime(2026,1,day,h,tzinfo=timezone.utc)

def test_night():
    assert w().allows(stamp(1,23))

def test_midnight():
    assert w().allows(stamp(2,0))

def test_end():
    assert not w().allows(stamp(2,2))

def test_origin_day():
    assert w(weekdays=[3]).active_day(stamp(2,1))==3

def test_wrong_day():
    assert not w(weekdays=[4]).allows(stamp(2,1))

def test_daytime():
    assert ExecutionWindow('UTC',time(9),time(10)).active_day(stamp(1,9))==3

def test_naive():
    with pytest.raises(ValueError):w().allows(datetime(2026,1,1))

def test_boolean():
    with pytest.raises(ValueError):w(weekdays=[True])

def test_duplicate():
    with pytest.raises(ValueError):w(weekdays=[1,1])

def test_infinite():
    with pytest.raises(ValueError):w(weekdays=repeat(1))
