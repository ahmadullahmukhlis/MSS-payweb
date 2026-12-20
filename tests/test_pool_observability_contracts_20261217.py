import pytest
from pyweb import database_pool_observability as m
from unittest.mock import patch
def snapshot():return {"type":"QueuePool","size":5,"checkedin":2,"checkedout":3,"overflow":-2}

def test_pool_capacity():
    assert m.pool_capacity(snapshot())==5

def test_checked_out():
    assert m.checked_out(snapshot())==3

def test_pool_utilization():
    assert m.pool_utilization(snapshot())==.6

def test_overflow_connections():
    assert m.overflow_connections(snapshot())==0

def test_pool_saturated():
    assert m.pool_saturated(snapshot()) is False

def test_pool_changes():
    assert m.pool_changes(snapshot(),{**snapshot(),"checkedout":4})["checkedout"]==1

def test_pool_report():
    assert m.pool_report(snapshot())["capacity"]==5

def test_database_pool_report():
    with patch.object(m,"pool_snapshot",return_value=snapshot()):assert m.database_pool_report(None)["utilization"]==.6

def test_require_pool_budget():
    with pytest.raises(RuntimeError):
        m.require_pool_budget(snapshot(),.5)

def test_pool_summary():
    assert m.pool_summary({"a":snapshot(),"b":{"type":"NullPool"}})["unknown"]==("b",)
