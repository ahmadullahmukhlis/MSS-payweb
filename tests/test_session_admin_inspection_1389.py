from unittest.mock import MagicMock
import pytest
from pyweb.security import Sessions,digest

@pytest.fixture
def setup(monkeypatch):
    monkeypatch.setattr("pyweb.security.time.time",lambda:100)
    db=MagicMock()
    return Sessions(db),db.transaction.return_value.__enter__.return_value

def test_expired_count(setup):
    sessions,s=setup;s.scalar.return_value=2
    assert sessions.expired_count(7)==2
    assert "expires <=" in str(s.scalar.call_args.args[0])

def test_active_counts(setup):
    sessions,s=setup;s.execute.return_value.all.return_value=[(7,3)]
    assert sessions.active_counts([7,8])=={7:3,8:0}

def test_revoke_token(setup):
    sessions,s=setup;s.execute.return_value.rowcount=1
    assert sessions.revoke_token(7,"a"*43)
    params=s.execute.call_args.args[0].compile().params.values()
    assert 7 in params and digest("a"*43) in params

def test_remaining(setup):
    sessions,s=setup;s.scalar.return_value=150
    assert sessions.remaining(7,"a"*43)==50
    s.scalar.return_value=None
    assert sessions.remaining(7,"a"*43) is None

def test_active_expirations(setup):
    sessions,s=setup;s.scalars.return_value=[120,150]
    assert sessions.active_expirations(7)==[120,150]
    assert list(s.scalars.call_args.args[0].selected_columns.keys())==["expires"]
