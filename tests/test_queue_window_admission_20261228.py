import pytest
from datetime import datetime,timedelta,timezone
from zoneinfo import ZoneInfo
from pyweb import queue_execution_window as m
T=datetime(2026,1,1,tzinfo=timezone.utc)
D=timedelta(seconds=10)

def test_utc_normalization_and_invalid_clock():
    zone=timezone(timedelta(hours=4))
    w=m.ExecutionWindow(T.astimezone(zone),(T+D).astimezone(zone))
    assert w.earliest.tzinfo is timezone.utc
    with pytest.raises(ValueError):w.state(None)

def test_empty_batch_still_checks_policy():
    with pytest.raises(ValueError):m.window_admission_batch({},None)
    with pytest.raises(ValueError):m.window_admission_batch({},T,estimate=-D)

def test_retry_overflow_is_not_admitted():
    w=m.ExecutionWindow(T,T+D)
    assert m.window_retry_at(w,T,timedelta.max) is None

def test_mixed_job_key_types():
    windows={1:m.ExecutionWindow(T,T+D),"a":m.ExecutionWindow(T,T+D)}
    plan=m.parallel_window_plan(windows,dict.fromkeys(windows,D),T,workers=2)
    assert len(plan["scheduled"])==2

def test_dst_elapsed_accounting():
    zone=ZoneInfo("America/New_York")
    a=datetime(2026,11,1,1,30,tzinfo=zone,fold=0)
    b=a.replace(fold=1)
    plan={"scheduled":[{"job":"x","start":a,"finish":b}],"rejected":[]}
    assert m.window_plan_busy_seconds(plan)==3600
    assert m.window_plan_utilization(plan,a)==1

def test_exact_duration_admission():
    w=m.ExecutionWindow(T,T+D)
    assert w.fits(T,D)
    assert not w.fits(T,D+timedelta(microseconds=1))
