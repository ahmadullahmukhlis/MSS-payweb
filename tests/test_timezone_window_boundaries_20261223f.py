import pytest
from datetime import datetime,date,time,timezone,timedelta
from zoneinfo import ZoneInfo
from pyweb import scheduler_timezone_window as m
UTC=timezone.utc

def test_wall_candidates():
    assert len(m.wall_candidates(ZoneInfo('America/New_York'),date(2024,11,3),time(1,30)))==2
    assert not m.wall_candidates(ZoneInfo('America/New_York'),date(2024,3,10),time(2,30))

def test_resolve_wall():
    with pytest.raises(ValueError): m.resolve_wall(ZoneInfo('America/New_York'),date(2024,3,10),time(2,30),nonexistent='raise')

def test_window_bounds():
    w=m.ExecutionWindow('UTC',time(22),time(2))
    a,b=m.window_bounds(w,date(2026,1,1));assert (b-a).total_seconds()==14400

def test_window_intervals():
    assert len(m.window_intervals(m.ExecutionWindow('UTC',time(9),time(17),weekdays=[0]),date(2026,1,5),7))==1

def test_window_next_open():
    w=m.ExecutionWindow('UTC',time(9),time(17));assert m.window_next_open(w,datetime(2026,1,1,8,tzinfo=UTC)).hour==9

def test_window_current_interval():
    w=m.ExecutionWindow('UTC',time(22),time(2));assert m.window_current_interval(w,datetime(2026,1,2,1,tzinfo=UTC))[0].day==1

def test_window_next_close():
    w=m.ExecutionWindow('UTC',time(9),time(17));assert m.window_next_close(w,datetime(2026,1,1,10,tzinfo=UTC)).hour==17

def test_window_duration():
    w=m.ExecutionWindow('America/New_York',time(0),time(4));assert m.window_duration(w,date(2024,3,10))==10800

def test_window_remaining():
    w=m.ExecutionWindow('UTC',time(9),time(17));assert m.window_remaining(w,datetime(2026,1,1,16,tzinfo=UTC))==3600

def test_window_overlap():
    w=m.ExecutionWindow('UTC',time(9),time(17));assert m.window_overlap(w,datetime(2026,1,1,8,tzinfo=UTC),datetime(2026,1,1,10,tzinfo=UTC))[0][0].hour==9
