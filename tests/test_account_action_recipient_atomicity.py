import pytest
from sqlalchemy import select,delete
from pyweb.database import Database
from pyweb.auth import User
from pyweb.accounts import Accounts,AccountState,AccountAction

@pytest.fixture
def accounts(tmp_path):
    db=Database("sqlite:///"+str(tmp_path/"actions.db"))
    for model in (User,AccountState,AccountAction):model.__table__.create(db.engine)
    with db.transaction() as s:
        s.add(User(id=1,email="original@example.test",password_hash="unused"))
    yield Accounts(db)
    db.dispose()

def test_email_lookup_and_token_persistence(accounts):
    email,raw=accounts.issue_reset_for_email("ORIGINAL@example.test")
    assert email=="original@example.test"
    assert len(raw)==43 and accounts.action_pending(1,"reset-password")
    with accounts.db.transaction() as s:
        assert accounts.consume(s,raw,"reset-password")==1
    with pytest.raises(ValueError):
        with accounts.db.transaction() as s:accounts.consume(s,raw,"reset-password")
    assert accounts.issue_reset_for_email("missing@example.test") is None

def test_changed_email_cannot_receive_old_request(accounts):
    with accounts.db.transaction() as s:s.get(User,1).email="new@example.test"
    assert accounts.issue_reset_for_email("original@example.test") is None
    assert accounts.issue_verification_for_user(1,expected_email="original@example.test") is None
    email,raw=accounts.issue_verification_for_user(1,expected_email="new@example.test")
    assert email=="new@example.test"
    accounts.verify_email(raw)
    assert accounts.email_verified(1)
    assert accounts.issue_verification_for_user(1) is None
    assert accounts.issue_verification_for_user(999) is None

@pytest.mark.parametrize("ttl",[True,0,-1,86401,1.5])
def test_invalid_lifetime(accounts,ttl):
    with pytest.raises(ValueError):accounts.issue_reset_for_email("original@example.test",ttl=ttl)
    with pytest.raises(ValueError):accounts.issue_verification_for_user(1,ttl=ttl)
    assert not accounts.action_pending(1,"reset-password")

def test_wrong_purpose_does_not_consume(accounts):
    _,raw=accounts.issue_reset_for_email("original@example.test")
    with pytest.raises(ValueError):accounts.verify_email(raw)
    assert accounts.action_pending(1,"reset-password")
