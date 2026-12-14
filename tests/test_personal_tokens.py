import pytest
from fastapi import FastAPI,Depends
from fastapi.testclient import TestClient
from pyweb import Database
from pyweb.auth import User
from pyweb.personal_tokens import PersonalToken,PersonalTokens
def test_scoped_token_lifecycle(tmp_path):
    db=Database("sqlite:///"+str(tmp_path/"tokens.db"))
    for m in (User,PersonalToken):m.__table__.create(db.engine)
    try:
        with db.transaction() as s:s.add(User(id=1,email="u@example.test",password_hash="x"))
        service=PersonalTokens(db,["read","write"],lambda u,a,abilities:"write" not in abilities)
        user={"id":1};issued=service.issue(user,"CLI",["read"])
        with pytest.raises(PermissionError):service.issue(user,"CLI",["write"])
        app=FastAPI()
        @app.get("/")
        def root(u=Depends(service.require("read"))):return u
        with TestClient(app) as c:
            assert c.get("/").status_code==401
            headers={"Authorization":"Bearer "+issued["token"]}
            assert c.get("/",headers=headers).json()["id"]==1
            assert service.listing(user)["data"][0]["last_used"] is not None
            assert not service.revoke({"id":2},issued["id"])
            assert service.revoke(user,issued["id"])
            assert c.get("/",headers=headers).status_code==401
    finally:db.engine.dispose()
