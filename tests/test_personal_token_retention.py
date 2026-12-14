from pyweb import Database
from pyweb.auth import User
from pyweb.personal_tokens import PersonalTokens,PersonalToken
from pyweb.personal_token_retention import prune_personal_tokens
def test_pruning_is_bounded_and_keeps_live_tokens():
    db=Database("sqlite://");User.__table__.create(db.engine);PersonalToken.__table__.create(db.engine)
    try:
        service=PersonalTokens(db,["read"],lambda *a:True)
        with db.transaction() as s:
            s.add(User(id=1,email="user@example.test",password_hash="x"));s.flush()
            for i,expiry in enumerate([99,100,101]):
                s.add(PersonalToken(id=f"{i:032x}",digest=f"{i:064x}",owner=1,name="test",abilities='["read"]',expires=expiry))
        assert prune_personal_tokens(service,limit=1,now=100)=={"removed":1,"more":True}
        assert prune_personal_tokens(service,limit=1,now=100)=={"removed":1,"more":False}
        with db.transaction() as s:assert s.get(PersonalToken,f"{2:032x}") is not None
    finally:db.engine.dispose()
