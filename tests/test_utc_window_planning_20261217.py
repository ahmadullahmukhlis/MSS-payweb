import pytest
from pyweb import scheduler_clock_window_policy as m
from datetime import datetime,timezone
def at(hour):return datetime(2026,12,17,hour,tzinfo=timezone.utc)

def test_window_hours():
    assert m.window_hours(22,2)==(22,23,0,1)

def test_window_duration():
    assert m.window_duration(22,2)==14400

def test_window_bounds():
    assert m.window_bounds(at(1),start_hour=22,end_hour=2)[1]==at(2)

def test_next_opening():
    assert m.next_opening(at(8),start_hour=9,end_hour=17)==at(9)

def test_seconds_until_open():
    assert m.seconds_until_open(at(8),start_hour=9,end_hour=17)==3600

def test_seconds_until_close():
    assert m.seconds_until_close(at(16),start_hour=9,end_hour=17)==3600

def test_filter_window_instants():
    assert m.filter_window_instants([at(8),at(9)],start_hour=9,end_hour=17)==(at(9),)

def test_window_report():
    assert m.window_report(at(10),start_hour=9,end_hour=17)["allowed"]

def test_require_window():
    with pytest.raises(RuntimeError):
        m.require_window(at(8),start_hour=9,end_hour=17)

def test_windowed_task_with_skip():
    seen=[];m.windowed_task_with_skip(lambda:1,on_skip=seen.append,start_hour=9,end_hour=17,clock=lambda:at(8))();assert seen[0]["opens_in"]==3600
