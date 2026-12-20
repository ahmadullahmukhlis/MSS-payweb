import pytest
import json
from pyweb import queue_worker_health_probe as m
from unittest.mock import patch
def health():return {"healthy":False,"expired":2,"missing":1}

def test_validate_health():
    with pytest.raises(ValueError):
        m.validate_health({"healthy":True,"expired":-1,"missing":0})

def test_unhealthy_leases():
    assert m.unhealthy_leases(health())==3

def test_lease_budget_remaining():
    assert m.lease_budget_remaining(health(),5)==2

def test_lease_budget_exceeded():
    assert m.lease_budget_exceeded(health(),2)

def test_require_healthy_leases():
    with pytest.raises(RuntimeError):
        m.require_healthy_leases(health())

def test_lease_report():
    with patch.object(m,"lease_health",return_value=health()):assert m.lease_report(None,maximum=2)["unhealthy"]==3

def test_lease_changes():
    assert m.lease_changes(health(),{"healthy":True,"expired":0,"missing":0})=={"expired":-2,"missing":-1}

def test_unhealthy_queues():
    assert m.unhealthy_queues({"a":health()})==("a",)

def test_probe_queues():
    with patch.object(m,"lease_report",return_value=health()):assert m.probe_queues({"a":None})=={"a":health()}

def test_fleet_health_report():
    assert m.fleet_health_report({"a":health()})["expired"]==2
