import pytest
from pyweb import http_request_timing_middleware as t
def row(ms=1,status=200,completed=True): return {"method":"GET","route":"/a","status":status,"completed":completed,"elapsed_ms":ms}
def test_completed(): assert t.completed_observations([row(),row(completed=False)])==(row(),)
def test_failed(): assert len(t.failed_observations([row(),row(status=503)]))==1
def test_methods(): assert t.method_reports([row()])["GET"]["count"]==1
def test_extremes(): assert t.latency_extremes([row(1),row(5)])=={"min_ms":1,"max_ms":5}
def test_rate(): assert t.timing_success_rate([row(),row(status=500)])==.5
def test_slo(): assert t.timing_slo([row(1),row(10)],maximum_ms=5,target=.5)["met"]
def test_route(): assert t.route_slo([row()],maximum_ms=5,target=1)[("GET","/a")]["met"]
def test_histogram(): assert t.timing_histogram([row(1),row(5),row(9)],[1,5])==((1,1),(5,1),(None,1))
def test_snapshot():
    r=t.TimingRecorder();r(row());t.recorder_snapshot(r)[0]["status"]=500;assert r.rows[0]["status"]==200
def test_drain():
    r=t.TimingRecorder(1);r(row());r(row(2));assert t.recorder_drain(r)=={"rows":(row(2),),"dropped":1}
    assert not r.rows and r.dropped==0
