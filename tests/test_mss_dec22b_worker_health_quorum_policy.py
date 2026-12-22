from pyweb import queue_worker_health_probe as m
import pytest
rows={'a':{'healthy':True,'expired':0,'missing':0},'b':{'healthy':False,'expired':1,'missing':1}}

def test_lease_quorum_policy():
    assert m.lease_quorum_policy(minimum_healthy=1,maximum_unhealthy=2)['required']==()

def test_lease_quorum_report():
    assert m.lease_quorum_report(rows,m.lease_quorum_policy(minimum_healthy=1,maximum_unhealthy=2))['ready']

def test_lease_quorum_require():
    assert m.lease_quorum_require(rows,m.lease_quorum_policy(minimum_healthy=1,maximum_unhealthy=2))['healthy']==('a',)

def test_lease_fleet_snapshot():
    assert m.lease_fleet_snapshot(rows)==rows

def test_lease_fleet_digest():
    assert len(m.lease_fleet_digest(rows))==64

def test_lease_fleet_verify():
    assert m.lease_fleet_verify(rows,m.lease_fleet_digest(rows))==rows

def test_lease_fleet_require_improvement():
    assert m.lease_fleet_require_improvement(rows,rows)['added']==()

def test_lease_queue_budgets():
    assert m.lease_queue_budgets(rows,{'a':0,'b':1})=={'a':False,'b':True}

def test_lease_queue_require_budgets():
    assert m.lease_queue_require_budgets(rows,{'a':0,'b':2})=={'a':False,'b':False}

def test_lease_quorum_probe():
    assert _probe()['ready']

def _probe():
    from unittest.mock import patch
    with patch.object(m,'probe_queues',return_value=rows):
        return m.lease_quorum_probe({},m.lease_quorum_policy(minimum_healthy=1,maximum_unhealthy=2))
