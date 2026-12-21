from pyweb import scheduler_clock_window_policy as m
from datetime import datetime,timezone,timedelta
import pytest
t=datetime(2026,1,1,10,30,tzinfo=timezone.utc)
p={'start_hour':10,'start_minute':15,'end_hour':11,'end_minute':45}

def test_window_minutes():
    assert m.window_minutes(**p)==90

def test_window_minute_indices():
    assert m.window_minute_indices(**p)[0]==615

def test_utc_minute_bounds():
    assert m.utc_minute_bounds(t,**p)==(t-timedelta(minutes=15),t+timedelta(minutes=75))

def test_utc_next_minute_opening():
    assert m.utc_next_minute_opening(t,**p)==t-timedelta(minutes=15)+timedelta(days=1)

def test_utc_minute_seconds_until_open():
    assert m.utc_minute_seconds_until_open(t,**p)==0

def test_utc_minute_seconds_until_close():
    assert m.utc_minute_seconds_until_close(t,**p)==4500

def test_utc_minute_window_report():
    assert m.utc_minute_window_report(t,**p)=={'allowed':True,'opens_in':0,'closes_in':4500}

def test_minute_window_overlaps():
    assert m.minute_window_overlaps(p,{'start_hour':11,'end_hour':12})

def test_minute_window_contains():
    assert m.minute_window_contains(p,{'start_hour':10,'start_minute':30,'end_hour':11})

def test_utc_minute_window_can_finish():
    assert m.utc_minute_window_can_finish(t,timedelta(minutes=75),**p)

def test_overnight():
    policy={'start_hour':23,'start_minute':30,'end_hour':1,'end_minute':15}
    now=datetime(2026,1,2,0,30,tzinfo=timezone.utc)
    assert m.utc_minute_seconds_until_close(now,**policy)==2700
