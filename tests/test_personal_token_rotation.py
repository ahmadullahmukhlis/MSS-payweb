import pytest
from pyweb import Database
from pyweb.auth import User
from pyweb.personal_tokens import PersonalTokens,PersonalToken
from pyweb.personal_token_rotation import rotate_token
from pyweb.security import digest
def test_rotation_preserves_expiry_and_invalidates_prior_digest():
    db=Database("sqlite://");User.__table__.create(db.engine);PersonalToken.__table__.create(db.engine)
    try:
        with db.transaction() as s:s.add(User(id=1,email="a@example.test",password_hash="x"))
        user={"id":1};service=PersonalTokens(db,["read","write"],lambda u,a,v:u["id"]==1)
        original=service.issue(user,"test",["read"])
        expiry=service.listing(user)["data"][0]["expires"]
        with pytest.raises(PermissionError):rotate_token(service,{"id":2},original["id"])
        rotated=rotate_token(service,user,original["id"])
        assert rotated["expires"]==expiry and rotated["token"]!=original["token"]
        with db.transaction() as s:
            row=s.get(PersonalToken,original["id"])
            assert row.digest==digest(rotated["token"]) and row.digest!=digest(original["token"])
        assert service.listing(user)["data"][0]["abilities"]==["read"]
    finally:db.engine.dispose()
