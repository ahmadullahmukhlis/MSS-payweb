from pyweb import queue_execution_window as m
from datetime import datetime,timezone,timedelta
import pytest
now=datetime(2026,1,1,tzinfo=timezone.utc)
sec=lambda n:timedelta(seconds=n)
windows={'a':m.ExecutionWindow(now,now+sec(10)),'b':m.ExecutionWindow(now+sec(2),now+sec(20))}
estimates={'a':sec(3),'b':sec(4)}
plan=m.window_serial_plan(windows,estimates,now)

def test_window_plan_validate():
    assert m.window_plan_validate(plan,windows,estimates,now)==plan

def test_window_plan_job_ids():
    assert m.window_plan_job_ids(plan)==('a','b')

def test_window_plan_finish():
    assert m.window_plan_finish(plan,now)==now+sec(7)

def test_window_plan_busy_seconds():
    assert m.window_plan_busy_seconds(plan)==7

def test_window_plan_idle_seconds():
    assert m.window_plan_idle_seconds(plan,now)==0

def test_window_plan_slacks():
    assert m.window_plan_slacks(plan,windows)=={'a':7,'b':13}

def test_window_plan_require_complete():
    assert m.window_plan_require_complete(plan,windows,estimates,now)==plan

def test_window_plan_utilization():
    assert m.window_plan_utilization(plan,now)==1

def test_window_plan_report():
    assert m.window_plan_report(plan,windows,estimates,now)['scheduled']==2

def test_window_verified_serial_plan():
    assert m.window_verified_serial_plan(windows,estimates,now)==plan

def test_reject_missing_jobs():
    with pytest.raises(ValueError):
        m.window_plan_validate({'scheduled':(), 'rejected':()},windows,estimates,now)
