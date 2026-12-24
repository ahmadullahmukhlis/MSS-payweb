import secrets,time
import pytest
from fastapi import FastAPI,Depends
from fastapi.testclient import TestClient
from pyweb import Database
from pyweb.auth import Auth,User,Token
from pyweb.security import digest
from pyweb.sanctum import ScopedToken,ScopedTokens
from pyweb.sanctum_routes import token_router

@pytest.fixture
def setup(tmp_path):
    db=Database("sqlite:///"+str(tmp_path/"tokens.db"))
    for model in (User,Token,ScopedToken):model.__table__.create(db.engine)
    raw,other=secrets.token_urlsafe(32),secrets.token_urlsafe(32)
    with db.transaction() as s:
        owner=User.create(s,email="owner@example.org",password_hash="x").id
        for token in (raw,other):
            s.add(Token(digest=digest(token),user_id=owner,expires=int(time.time())+3600))
    service=ScopedTokens(db,["read","write"])
    yield db,service,owner,raw,other
    db.engine.dispose()

def test_rotation_narrows_and_revokes_original(setup):
    db,service,owner,parent,_=setup
    old=service.issue(owner,parent,["read","write"],ttl=100)
    expires=service.listing(owner)["data"][0]["expires"]
    new=service.rotate(owner,parent,old["id"],["read"],ttl=3600)
    assert new["id"]!=old["id"] and new["token"]!=old["token"]
    assert service.listing(owner)["data"]==[{"id":new["id"],"abilities":["read"],"expires":expires}]
    with pytest.raises(PermissionError):
        service.rotate(owner,parent,old["id"],["read"])
    app=FastAPI()
    @app.get("/read")
    def read(user=Depends(service.require("read"))):return user
    @app.get("/write")
    def write(user=Depends(service.require("write"))):return user
    with TestClient(app) as c:
        assert c.get("/read",headers={"Authorization":"Bearer "+old["token"]}).status_code==401
        assert c.get("/read",headers={"Authorization":"Bearer "+new["token"]}).status_code==200
        assert c.get("/write",headers={"Authorization":"Bearer "+new["token"]}).status_code==403

def test_wrong_parent_owner_and_widening_preserve_old(setup):
    db,service,owner,parent,other=setup
    old=service.issue(owner,parent,["read"])
    for user,raw,abilities in [(owner+1,parent,["read"]),(owner,other,["read"]),(owner,parent,["write"])]:
        with pytest.raises(PermissionError):
            service.rotate(user,raw,old["id"],abilities)
    assert service.listing(owner)["data"][0]["id"]==old["id"]

def test_endpoint_policy_and_no_store(setup):
    db,service,owner,parent,_=setup
    old=service.issue(owner,parent,["read"])
    app=FastAPI()
    app.include_router(token_router(Auth(db),service,lambda u,a,abilities:"write" not in abilities))
    with TestClient(app) as c:
        path="/account/tokens/"+old["id"]+"/rotate"
        headers={"Authorization":"Bearer "+parent}
        assert c.post(path,headers=headers,json={"abilities":["write"]}).status_code==403
        response=c.post(path,headers=headers,json={"abilities":["read"]})
        assert response.status_code==201
        assert response.headers["cache-control"]=="no-store"
        assert service.listing(owner)["data"][0]["id"]==response.json()["id"]

def test_expired_parent_or_token_denied(setup):
    db,service,owner,parent,_=setup
    old=service.issue(owner,parent,["read"])
    with db.transaction() as s:s.get(ScopedToken,old["id"]).expires=0
    with pytest.raises(PermissionError):service.rotate(owner,parent,old["id"],["read"])
    second=service.issue(owner,parent,["read"])
    with db.transaction() as s:s.get(Token,digest(parent)).expires=0
    with pytest.raises(PermissionError):service.rotate(owner,parent,second["id"],["read"])
