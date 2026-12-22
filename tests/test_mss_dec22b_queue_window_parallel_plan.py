from pyweb import queue_execution_window as m
from datetime import datetime,timezone,timedelta
import pytest
now=datetime(2026,1,1,tzinfo=timezone.utc)
w={'a':m.ExecutionWindow(now,now+timedelta(seconds=10)),'b':m.ExecutionWindow(now,now+timedelta(seconds=10))}
e={k:timedelta(seconds=6) for k in w}
def plan(): return m.window_parallel_plan(w,e,now,workers=2)

def test_window_parallel_plan():
    assert len(plan()['scheduled'])==2

def test_window_parallel_validate():
    assert m.window_parallel_validate(plan(),w,e,now)==plan()

def test_window_parallel_require_complete():
    assert not m.window_parallel_require_complete(plan(),w,e,now)['rejected']

def test_window_parallel_worker_jobs():
    assert m.window_parallel_worker_jobs(plan())=={0:('a',),1:('b',)}

def test_window_parallel_finish():
    assert m.window_parallel_finish(plan(),now)==now+timedelta(seconds=6)

def test_window_parallel_busy():
    assert m.window_parallel_busy(plan())=={0:6,1:6}

def test_window_parallel_utilization():
    assert m.window_parallel_utilization(plan(),now)==1

def test_window_parallel_report():
    assert m.window_parallel_report(plan(),w,e,now)['scheduled']==2

def test_window_parallel_minimum():
    assert m.window_parallel_minimum(w,e,now)['workers']==2

def test_window_parallel_deadline_gate():
    assert m.window_parallel_deadline_gate(plan(),w,e,now,now+timedelta(seconds=6))==plan()
