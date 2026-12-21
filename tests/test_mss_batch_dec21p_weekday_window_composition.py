from pyweb import scheduler_weekday_windows as m
from datetime import datetime,time,timezone
import pytest
w=m.weekday_window([0,1],time(9),time(17))
overnight=m.weekday_window([0],time(22),time(2))
t=datetime(2026,1,5,10,tzinfo=timezone.utc)

def test_window_shift_days():
    assert m.window_shift_days(w,1).weekdays==frozenset({1,2})

def test_window_with_times():
    assert m.window_with_times(w,time(10),time(11)).start==time(10)

def test_window_add_weekdays():
    assert m.window_add_weekdays(w,[2]).weekdays==frozenset({0,1,2})

def test_window_remove_weekdays():
    assert m.window_remove_weekdays(w,[0]).weekdays==frozenset({1})

def test_window_weekly_intervals():
    assert len(m.window_weekly_intervals(overnight))==1

def test_window_overlaps():
    assert m.window_overlaps(w,m.weekday_window([0],time(16),time(18)))

def test_window_disjoint():
    assert m.window_disjoint(w,overnight)

def test_window_contains_window():
    assert m.window_contains_window(w,m.weekday_window([0],time(10),time(11)))

def test_window_matching():
    assert m.window_matching([w,overnight],t)==(w,)

def test_window_conflicts():
    assert m.window_conflicts([w,overnight,w])==((0,2),)

def test_sunday_rollover():
    sunday=m.weekday_window([6],time(22),time(2))
    monday=m.weekday_window([0],time(1),time(3))
    assert m.window_overlaps(sunday,monday)
