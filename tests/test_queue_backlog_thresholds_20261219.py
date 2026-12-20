import pytest
from pyweb import queue_backlog_observability as m
from unittest.mock import patch
def sample():return {"counts":{"pending":5,"running":2,"failed":1},"oldest_ready_age_seconds":30,"expired_leases":1}

def test_validate_snapshot():
    with pytest.raises(ValueError):m.validate_snapshot({"counts":{"pending":-1}})

def test_pending_count():
    assert m.pending_count(sample())==5

def test_total_jobs():
    assert m.total_jobs(sample())==8

def test_validate_thresholds():
    with pytest.raises(ValueError):m.validate_thresholds(True,1,1)

def test_backlog_violations():
    assert m.backlog_violations(sample())==("expired",)

def test_backlog_report():
    assert not m.backlog_report(sample())["healthy"]

def test_require_healthy_backlog():
    with pytest.raises(RuntimeError):m.require_healthy_backlog(sample())

def test_backlog_changes():
    assert m.backlog_changes(sample(),sample())["pending"]==0

def test_queue_report():
    with patch.object(m,"snapshot",return_value=sample()):assert m.queue_report(None)["total"]==8

def test_fleet_report():
    with patch.object(m,"queue_report",return_value={"healthy":False}):assert m.fleet_report({"a":None})["unhealthy"]==("a",)
