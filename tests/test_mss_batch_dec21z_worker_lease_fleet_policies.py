import pytest
from pyweb import queue_worker_health_probe as m
good={'healthy':True,'expired':0,'missing':0}
bad={'healthy':False,'expired':1,'missing':2}

def test_validate_fleet_health():
    assert m.validate_fleet_health({'a':good})=={'a':good}

def test_lease_healthy_queues():
    assert m.lease_healthy_queues({'a':good,'b':bad})==('a',)

def test_lease_fleet_unhealthy_count():
    assert m.lease_fleet_unhealthy_count({'a':good,'b':bad})==3

def test_lease_fleet_require_budget():
    assert m.lease_fleet_require_budget({'a':good},0)=={'a':good}

def test_lease_fleet_changes():
    assert m.lease_fleet_changes({'a':good},{'a':bad})['changes']['a']=={'expired':1,'missing':2}

def test_lease_fleet_recovered():
    assert m.lease_fleet_recovered({'a':bad},{'a':good})==('a',)

def test_lease_fleet_regressed():
    assert m.lease_fleet_regressed({'a':good},{'a':bad})==('a',)

def test_lease_fleet_require_healthy():
    assert m.lease_fleet_require_healthy({'a':good})=={'a':good}

def test_lease_ranked_queues():
    assert m.lease_ranked_queues({'a':good,'b':bad})==('b','a')

def test_lease_fleet_policy_report():
    assert m.lease_fleet_policy_report({'a':bad},maximum=3)['within_budget']

