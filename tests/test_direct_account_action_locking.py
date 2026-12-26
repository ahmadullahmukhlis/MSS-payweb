import pytest
from pyweb.database import Database
from pyweb.auth import User
from pyweb.accounts import Accounts,AccountAction

def test_direct_account_actions_and_exact_revocation(tmp_path):
    db=Database("sqlite:///"+str(tmp_path/"account.db"))
    User.__table__.create(db.engine);AccountAction.__table__.create(db.engine)
    with db.transaction() as s:
        s.add_all([User(id=i,email=f"{i}@example.test",password_hash="unused") for i in (1,2)])
    a=Accounts(db)
    try:
        for uid in (True,0,3):
            with pytest.raises(ValueError):a.issue(uid,"reset-password")
        for ttl in (True,0,-1,86401):
            with pytest.raises(ValueError):a.issue(1,"reset-password",ttl=ttl)
        one=a.issue(1,"reset-password")
        another=a.issue(1,"reset-password")
        verify=a.issue(1,"verify-email")
        assert not a.revoke_action_token(2,"reset-password",one)
        assert not a.revoke_action_token(1,"verify-email",one)
        assert a.revoke_action_token(1,"reset-password",one)
        assert not a.revoke_action_token(1,"reset-password",one)
        with db.transaction() as s:
            with pytest.raises(ValueError):a.consume(s,"bad","reset-password")
            assert a.consume(s,another,"reset-password")==1
        assert a.revoke_action_token(1,"verify-email",verify)
        assert a.revoke_actions(3)==0
        assert a.prune_account_actions(3)==0
    finally:db.dispose()
