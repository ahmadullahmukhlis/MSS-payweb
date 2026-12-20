import pytest
from datetime import datetime,timezone,timedelta
from pyweb.scheduler_clock_window_policy import within_window,windowed_task
def stamp(h,m=0):return datetime(2026,1,1,h,m,tzinfo=timezone.utc)
def w(h,m,**kw):return within_window(stamp(h,m),start_hour=9,end_hour=10,**kw)

def test_legacy():
    assert w(9,0) and not w(10,0)

def test_start():
    assert w(9,30,start_minute=30)

def test_before():
    assert not w(9,29,start_minute=30)

def test_end():
    assert not w(10,15,end_minute=15)

def test_same_hour():
    assert within_window(stamp(9,20),start_hour=9,end_hour=9,start_minute=10,end_minute=30)

def test_overnight():
    assert within_window(stamp(0,15),start_hour=23,end_hour=0,end_minute=30)

def test_timezone():
    assert within_window(stamp(9).astimezone(timezone(timedelta(hours=5))),start_hour=9,end_hour=10)

def test_invalid_minute():
    with pytest.raises(ValueError):w(9,0,start_minute=60)

def test_eager():
    with pytest.raises(ValueError):windowed_task(lambda:1,start_hour=9,end_hour=9)

def test_callback():
    assert windowed_task(lambda:7,start_hour=9,end_hour=10,clock=lambda:stamp(9))()==7
