from pyweb import queue_worker_heartbeat_state as m
from datetime import datetime,timedelta,timezone
import pytest
now=datetime(2026,1,1,tzinfo=timezone.utc)
rows=[m.WorkerHeartbeat('a',now,timedelta(seconds=10)),m.WorkerHeartbeat('b',now-timedelta(seconds=20),timedelta(seconds=10))]

def test_heartbeat_freshness_policy():
    assert m.heartbeat_freshness_policy(maximum_age=timedelta(seconds=5))['maximum_future_skew']==timedelta(0)

def test_heartbeat_freshness_state():
    assert m.heartbeat_freshness_state(rows[1],now,m.heartbeat_freshness_policy(maximum_age=timedelta(seconds=5)))=='expired'

def test_heartbeat_freshness_inventory():
    assert m.heartbeat_freshness_inventory(rows,now,m.heartbeat_freshness_policy(maximum_age=timedelta(seconds=5)))=={'a':'fresh','b':'expired'}

def test_heartbeat_freshness_counts():
    assert m.heartbeat_freshness_counts(rows,now,m.heartbeat_freshness_policy(maximum_age=timedelta(seconds=5)))=={'fresh':1,'expired':1}

def test_heartbeat_quorum_report():
    assert m.heartbeat_quorum_report(rows,now,m.heartbeat_freshness_policy(maximum_age=timedelta(seconds=5)),minimum=1)['ready']

def test_heartbeat_quorum_require():
    assert m.heartbeat_quorum_require(rows,now,m.heartbeat_freshness_policy(maximum_age=timedelta(seconds=5)),minimum=1)['fresh']==('a',)

def test_heartbeat_freshness_changes():
    assert m.heartbeat_freshness_changes(rows,rows[:1],now,m.heartbeat_freshness_policy(maximum_age=timedelta(seconds=5)))['removed']==('b',)

def test_heartbeat_snapshot_digest():
    assert m.heartbeat_snapshot_digest(rows)==m.heartbeat_snapshot_digest(rows[::-1])

def test_heartbeat_snapshot_verify():
    assert len(m.heartbeat_snapshot_verify(rows,m.heartbeat_snapshot_digest(rows)))==2

def test_heartbeat_registry_quorum():
    assert not m.heartbeat_registry_quorum(m.HeartbeatRegistry(),now,m.heartbeat_freshness_policy(maximum_age=timedelta(seconds=5)),minimum=1)['ready']
