import pytest
from datetime import datetime,timedelta,timezone
from pyweb.time_window import TimeWindow
@pytest.fixture
def w():return TimeWindow(datetime(2026,1,1,tzinfo=timezone.utc),datetime(2026,1,1,2,tzinfo=timezone.utc))

def test_midpoint(w):
    assert w.midpoint().hour==1

def test_before(w):
    assert w.before(w.end)

def test_after(w):
    assert not w.after(w.start)

def test_elapsed_at(w):
    assert w.elapsed_at(w.midpoint())==timedelta(hours=1)

def test_remaining_at(w):
    assert w.remaining_at(w.end)==timedelta(0)

def test_progress_at(w):
    assert w.progress_at(w.midpoint())==.5

def test_expand(w):
    assert w.expand(timedelta(hours=1),timedelta(0)).seconds==10800

def test_shrink(w):
    assert w.shrink(timedelta(minutes=30),timedelta(minutes=30)).seconds==3600

def test_split_equal(w):
    assert len(w.split_equal(4))==4 and w.split_equal(4)[0].seconds==1800

def test_as_dict(w):
    assert w.as_dict()['seconds']==7200
