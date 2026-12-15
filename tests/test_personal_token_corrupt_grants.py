from fastapi import FastAPI,Depends
from fastapi.testclient import TestClient
from pyweb import Database
from pyweb.auth import User
from pyweb.personal_tokens import PersonalTokens,PersonalToken

def test_corrupt_grants_fail_closed(tmp_path):
    db=Database("sqlite:///"+str(tmp_path/"tokens.db"))
    User.__table__.create(db.engine);PersonalToken.__table__.create(db.engine)
    try:
        with db.transaction() as s:s.add(User(id=1,email="owner@example.test",password_hash="x"))
        service=PersonalTokens(db,["read"],lambda *args:True)
        result=service.issue({"id":1},"test",["read"])
        app=FastAPI()
        @app.get("/protected")
        def protected(user=Depends(service.require("read"))):return user
        with TestClient(app) as c:
            headers={"Authorization":"Bearer "+result["token"]}
            assert c.get("/protected",headers=headers).status_code==200
            for value in ('{"read":true}','"read"','[["read"]]','invalid'):
                with db.transaction() as s:s.get(PersonalToken,result["id"]).abilities=value
                assert c.get("/protected",headers=headers).status_code==403
    finally:db.engine.dispose()
