import time
from pyweb import Database
from pyweb.auth import User,Token
from pyweb.accounts import AccountState,Accounts
from pyweb.security import BrowserSession,Encryption
from pyweb.recovery import RecoveryCode
from pyweb.personal_tokens import PersonalToken,PersonalTokens

def test_mfa_enrollment_revokes_personal_tokens_for_owner_only():
    db=Database("sqlite://")
    for model in (User,Token,AccountState,BrowserSession,RecoveryCode,PersonalToken):
        model.__table__.create(db.engine)
    try:
        with db.transaction() as s:
            s.add_all([User(id=i,email=f"user{i}@example.test",password_hash="test") for i in (1,2)])
        service=PersonalTokens(db,["read"],lambda *args:True)
        first=service.issue({"id":1},"old",["read"])
        second=service.issue({"id":2},"other",["read"])
        accounts=Accounts(db,Encryption([Encryption.key()]))
        secret=accounts.new_secret()
        accounts.enable_mfa(1,secret,accounts.code(secret,int(time.time())//30))
        with db.transaction() as s:
            assert s.get(PersonalToken,first["id"]) is None
            assert s.get(PersonalToken,second["id"]) is not None
            assert s.get(AccountState,1).mfa_secret is not None
    finally:db.engine.dispose()
