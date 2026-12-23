import pytest,time
from pyweb.auth import User
from pyweb.database import Database
from pyweb.accounts import Accounts,AccountState,AccountAction
@pytest.fixture
def a():
    db=Database("sqlite://")
    for model in (User,AccountState,AccountAction): model.__table__.create(db.engine)
    with db.transaction() as s:
        User.create(s,id=1,email="u@example.test",password_hash="test")
        User.create(s,id=2,email="v@example.test",password_hash="test")
    obj=Accounts(db)
    obj.issue(1,"verify-email")
    obj.issue(1,"reset-password")
    obj.issue(2,"verify-email")
    try: yield obj
    finally: db.dispose()

def test_account_status(a):
    assert a.account_status(1)=={'verified':False,'mfa_enabled':False}

def test_email_verified(a):
    assert not a.email_verified(1)

def test_mfa_enabled(a):
    assert not a.mfa_enabled(1)

def test_action_counts(a):
    assert a.action_counts(1)=={'verify-email':1,'reset-password':1,'mfa-enroll':0}

def test_action_pending(a):
    assert a.action_pending(1,'verify-email')

def test_revoke_actions(a):
    assert a.revoke_actions(1,'verify-email')==1 and a.action_pending(2,'verify-email')

def test_action_expirations(a):
    assert len(a.action_expirations(1,'verify-email'))==1

def test_prune_expired_actions(a):
    assert a.prune_expired_actions()==0

def test_prune_account_actions(a):
    assert a.prune_account_actions(1)==0

def test_account_security_report(a):
    assert a.account_security_report(1)['pending_actions']['reset-password']==1
