import pytest
from fastapi import FastAPI,Depends
from fastapi.testclient import TestClient
from pyweb.auth import User
from pyweb.database import Database
from pyweb.personal_tokens import PersonalTokens,PersonalToken

@pytest.fixture
def setup():
    db=Database("sqlite://")
    User.__table__.metadata.create_all(db.engine,tables=[User.__table__,PersonalToken.__table__])
    with db.transaction() as s:s.add(User(id=1,email="owner@example.test",password_hash="unused"))
    service=PersonalTokens(db,["read","write"],lambda u,a,v:True)
    yield db,service
    db.dispose()

def test_validation(setup):
    db,s=setup
    for user in ({"id":True},{"id":0},{},None):
        with pytest.raises(PermissionError):s.issue(user,"Client",["read"])
    for name in (" ","bad\x7f"):
        with pytest.raises(ValueError):s.issue({"id":1},name,["read"])
    with pytest.raises(ValueError):s.issue({"id":1},"Client","read")
    with pytest.raises(ValueError):s.listing({"id":1},after=123)
    with pytest.raises(ValueError):PersonalTokens(db,["read"]*101,lambda *a:True)

def test_all_any_and_live_policy(setup):
    db,s=setup
    token=s.issue({"id":1},"Client",["read","write"])["token"]
    app=FastAPI()
    @app.get("/any")
    def any_guard(u=Depends(s.require_any("read","write"))):return u
    @app.get("/all")
    def all_guard(u=Depends(s.require("read","write"))):return u
    c=TestClient(app);h={"Authorization":"Bearer "+token}
    s.authorize=lambda u,a,v:v<=frozenset({"read"})
    assert c.get("/any",headers=h).status_code==200
    assert c.get("/all",headers=h).status_code==403
    assert c.get("/any").headers["www-authenticate"]=="Bearer"
    s.authorize=lambda *a:False
    assert c.get("/any",headers=h).status_code==403

def test_corrupt_storage_fails_closed(setup):
    db,s=setup
    created=s.issue({"id":1},"Client",["read"])
    with db.transaction() as session:session.get(PersonalToken,created["id"]).abilities='["read",{}]'
    assert s.listing({"id":1})["data"][0]["abilities"]==[]
    app=FastAPI()
    @app.get("/")
    def protected(u=Depends(s.require("read"))):return u
    assert TestClient(app).get("/",headers={"Authorization":"Bearer "+created["token"]}).status_code==403
