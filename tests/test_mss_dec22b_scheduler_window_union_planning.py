from pyweb import scheduler_clock_window_policy as m
from datetime import datetime,timedelta,timezone
now=datetime(2026,1,1,9,30,tzinfo=timezone.utc)
windows=[{'start_hour':9,'end_hour':10},{'start_hour':10,'end_hour':11}]

def test_utc_window_inventory():
    assert len(m.utc_window_inventory(windows))==2

def test_utc_window_union_minutes():
    assert len(m.utc_window_union_minutes(windows))==120

def test_utc_window_union_contains():
    assert m.utc_window_union_contains(windows,now)

def test_utc_window_union_bounds():
    assert m.utc_window_union_bounds(windows,now)[1].hour==11

def test_utc_window_union_next():
    assert m.utc_window_union_next(windows,now.replace(hour=8)).hour==9

def test_utc_window_union_can_finish():
    assert m.utc_window_union_can_finish(windows,now,timedelta(hours=1))

def test_utc_window_union_report():
    assert m.utc_window_union_report(windows,now)['minutes']==120

def test_utc_window_union_require():
    assert m.utc_window_union_require(windows,now,timedelta(minutes=10))==now

def test_utc_window_union_exclusions():
    assert len(m.utc_window_union_exclusions(windows,windows[:1]))==60

def test_utc_window_union_task():
    assert m.utc_window_union_task(lambda:3,windows,timedelta(minutes=1),clock=lambda:now)()==3
