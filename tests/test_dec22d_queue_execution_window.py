import pytest
from pyweb.queue_execution_window import *
T=datetime(2026,1,1,tzinfo=timezone.utc)
W={k:ExecutionWindow(T,T+timedelta(seconds=10)) for k in ("a","b")}
E={k:timedelta(seconds=5) for k in W}
P=parallel_window_plan(W,E,T,workers=2)
def test_plan():assert len(P["scheduled"])==2
def test_validate():assert parallel_window_validate(P,W,E,T)==P
def test_load():assert parallel_window_worker_load(P)=={0:5,1:5}
def test_span():assert parallel_window_makespan(P,T)==5
def test_utilization():assert parallel_window_utilization(P,T)==1
def test_require():assert parallel_window_require(P,W,E,T)==P
def test_dispatch():assert len(parallel_window_dispatches(P,T))==2
def test_waiting():assert not parallel_window_waiting(P,T)
def test_report():assert parallel_window_report(P,T)["scheduled"]==2
def test_compare():assert parallel_window_compare(W,E,T,[1,2])[1]["makespan"]==10
