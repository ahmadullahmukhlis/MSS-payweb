from sqlalchemy import select
from pyweb import Database
from pyweb.auth import User
from pyweb.personal_tokens import PersonalToken
from pyweb.account_token_revocation import revoke_personal_tokens
def test_revocation_optional_schema_owner_and_transaction():
    db=Database("sqlite://")
    User.__table__.create(db.engine)
    try:
        with db.transaction() as s:assert revoke_personal_tokens(s,1)==0
        PersonalToken.__table__.create(db.engine)
        with db.transaction() as s:
            s.add_all([User(id=1,email="a@example.test",password_hash="x"),User(id=2,email="b@example.test",password_hash="x")]);s.flush()
            for uid in (1,2):s.add(PersonalToken(id=str(uid)*32,digest=str(uid)*64,owner=uid,name="CLI",abilities='["read"]',expires=9999999999))
        with db.transaction() as s:assert revoke_personal_tokens(s,1)==1
        with db.transaction() as s:assert [r.owner for r in s.scalars(select(PersonalToken))]==[2]
    finally:db.engine.dispose()
