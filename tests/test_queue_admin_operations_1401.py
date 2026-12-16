from unittest.mock import MagicMock
import pytest
from pyweb.queue import Queue

@pytest.fixture
def setup():
    db=MagicMock()
    queue=Queue(db)
    queue.register("task",lambda payload:None)
    return queue,db.transaction.return_value.__enter__.return_value

def test_state_count(setup):
    q,s=setup;s.scalar.return_value=3
    assert q.state_count("failed",name="task")==3
    with pytest.raises(ValueError):q.state_count("invalid")

def test_next_available(setup):
    q,s=setup;s.scalar.return_value=120
    assert q.next_available()==120
    assert ["task"] in s.scalar.call_args.args[0].compile().params.values()

def test_retry_many(setup):
    q,s=setup;s.execute.return_value.rowcount=2
    assert q.retry_many_standalone([1,2])==2
    assert "group_id IS NULL" in str(s.execute.call_args.args[0])

def test_delete_finished(setup):
    q,s=setup;s.execute.return_value.rowcount=1
    assert q.delete_finished([1])==1
    stmt=s.execute.call_args.args[0]
    assert "group_id IS NULL" in str(stmt)
    assert ["done","cancelled"] in stmt.compile().params.values()

def test_expired_lease_count(setup):
    q,s=setup;s.scalar.return_value=2
    assert q.expired_lease_count()==2
    assert "lease_until <=" in str(s.scalar.call_args.args[0])
