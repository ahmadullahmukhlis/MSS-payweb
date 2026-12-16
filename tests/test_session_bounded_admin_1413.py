from unittest.mock import MagicMock
from pyweb.security import Sessions
import pytest

@pytest.fixture
def setup():
    db=MagicMock()
    return Sessions(db),db.transaction.return_value.__enter__.return_value

def test_expired_counts(setup):
    sessions,s=setup;s.execute.return_value.all.return_value=[(1,2)]
    assert sessions.expired_counts([1,2])=={1:2,2:0}

def test_revoke_users(setup):
    sessions,s=setup;s.execute.return_value.rowcount=3
    assert sessions.revoke_users([1,2])==3
    with pytest.raises(ValueError):sessions.revoke_users([True])

def test_prune_users(setup):
    sessions,s=setup;s.execute.return_value.rowcount=1
    assert sessions.prune_users([1])==1
    assert "expires <=" in str(s.execute.call_args.args[0])

def test_has_active(setup):
    sessions,s=setup;s.scalar.return_value=1
    assert sessions.has_active(1)
    s.scalar.return_value=0
    assert not sessions.has_active(1)

def test_earliest(setup):
    sessions,s=setup;s.scalar.return_value=200
    assert sessions.earliest_active_expiry(1)==200
    assert "min(" in str(s.scalar.call_args.args[0])
