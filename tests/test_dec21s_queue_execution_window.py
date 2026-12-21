import pytest
from datetime import datetime,timezone,timedelta
from pyweb import queue_execution_window as q
T=datetime(2026,1,1,tzinfo=timezone.utc)
def w(a=0,b=10): return q.ExecutionWindow(T+timedelta(seconds=a),T+timedelta(seconds=b))
def test_contains(): assert q.window_contains(w(),w(1,5))
def test_overlap(): assert not q.window_overlaps(w(),w(10,11))
def test_split(): assert q.window_split(w(),T+timedelta(seconds=5))==(w(0,5),w(5,10))
def test_delay(): assert q.window_delay_start(w(),T+timedelta(seconds=3))==w(3,10)
def test_slack(): assert q.window_slack(w(),T,timedelta(seconds=3))==7
def test_batch(): assert q.window_estimated_batch({"a":w()},{"a":timedelta(seconds=11)},T)["a"]["state"]=="rejected"
def test_order(): assert q.window_estimated_order({"a":w(),"b":w()},{"a":timedelta(seconds=1),"b":timedelta(seconds=3)},T)==("b","a")
def test_serial():
    p=q.window_serial_plan({"a":w(0,2),"b":w(0,2)},{"a":timedelta(seconds=2),"b":timedelta(seconds=2)},T)
    assert len(p["scheduled"])==1 and len(p["rejected"])==1
def test_report(): assert q.window_batch_report({"a":w()},{"a":timedelta(seconds=1)},T)=={"ready":1}
def test_next(): assert q.window_next_dispatch({"a":w(3,10)},{"a":timedelta(seconds=1)},T)==T+timedelta(seconds=3)
