from pyweb.database import Database
from pyweb.auth import User
from pyweb.accounts import AccountAction,Accounts
from pyweb.auth_account_action_revocation import revoke_actions

def test_revoke():
    db=Database("sqlite://")
    for model in (User,AccountAction):model.__table__.create(db.engine)
    with db.transaction() as s:uid=User.create(s,email="a@example.org",password_hash="test").id
    accounts=Accounts(db)
    accounts.issue(uid,"reset-password")
    accounts.issue(uid,"verify-email")
    with db.transaction() as s:
        assert revoke_actions(s,uid,"reset-password")==1
        assert AccountAction.query(s).count()==1
