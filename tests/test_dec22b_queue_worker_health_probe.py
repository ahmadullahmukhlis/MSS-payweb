import pytest
from pyweb.queue_worker_health_probe import *
def s(t,h=False):return {"stamp":t,"healthy":h,"expired":0 if h else 1,"missing":0}
R=[s(1,True),s(2),s(3)]
def test_sample():assert lease_health_sample(s(1),2)["stamp"]==2
def test_history():
    with pytest.raises(ValueError):lease_health_history([s(2),s(1)])
def test_window():assert len(lease_health_window(R,now=3,seconds=1))==2
def test_failure():assert lease_health_failure_streak(R)==2
def test_recovery():assert lease_health_recovery_streak([s(1,True)])==1
def test_report():assert lease_health_window_report(R,now=3,seconds=3)["peak"]==1
def test_incident():assert lease_health_incident(R,now=3,seconds=3,minimum_failures=2)["alert"]
def test_probe(monkeypatch):
    import pyweb.queue_worker_health_probe as m
    monkeypatch.setattr(m,"lease_health",lambda *a,**k:s(1))
    assert lease_health_probe_sample(None,clock=lambda:3)["stamp"]==3
def test_append():assert len(lease_health_append(R,s(4),capacity=2))==2
def test_recent():
    with pytest.raises(RuntimeError):lease_health_require_recent(R,now=10,max_age=1)
