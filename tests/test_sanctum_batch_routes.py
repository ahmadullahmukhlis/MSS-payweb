import secrets,time
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pyweb import Database
from pyweb.auth import Auth,User,Token
from pyweb.security import digest
from pyweb.sanctum import ScopedToken,ScopedTokens
from pyweb.sanctum_routes import token_router

@pytest.fixture
def api(tmp_path):
    db=Database("sqlite:///"+str(tmp_path/"tokens.db"))
    for model in (User,Token,ScopedToken):model.__table__.create(db.engine)
    raw=[secrets.token_urlsafe(32) for _ in range(2)]
    with db.transaction() as s:
        ids=[User.create(s,email=f"user{i}@example.org",password_hash="x").id for i in range(2)]
        s.add_all([Token(digest=digest(r),user_id=i,expires=int(time.time())+3600) for r,i in zip(raw,ids)])
    service=ScopedTokens(db,["read","write"])
    a,b=[service.issue(ids[0],raw[0],["read"])["id"] for _ in range(2)]
    foreign=service.issue(ids[1],raw[1],["write"])["id"]
    denied=set()
    app=FastAPI()
    app.include_router(token_router(Auth(db),service,lambda u,action,abilities:action not in denied))
    with TestClient(app) as c:
        yield c,{"Authorization":"Bearer "+raw[0]},a,b,foreign,denied
    db.engine.dispose()

PATH="/account/tokens/batch/"

def status(api,ids):
    c,h,*_=api
    return c.post(PATH+"status",headers=h,json={"identities":ids})

def revoke(api,ids,confirmed=True):
    c,h,*_=api
    return c.post(PATH+"revoke",headers=h,json={"identities":ids,"confirmed":confirmed})

def test_order_and_private_projection(api):
    _,_,a,b,foreign,_=api
    r=status(api,[b,foreign,a])
    assert r.status_code==200 and r.headers["Cache-Control"]=="private, no-store"
    assert [x["id"] for x in r.json()["data"]]==[b,a]
    assert r.json()["unavailable"]==1
    assert set(r.json()["data"][0])=={"id","active","expires","abilities"}

def test_atomic_revoke(api):
    _,_,a,b,_,_=api
    r=revoke(api,[a,b])
    assert r.status_code==204 and not r.content
    assert status(api,[a,b]).json()["data"]==[]

def test_foreign_rollback(api):
    _,_,a,_,foreign,_=api
    assert revoke(api,[a,foreign]).status_code==404
    assert status(api,[a]).json()["data"][0]["id"]==a

def test_missing_rollback(api):
    _,_,a,*_=api
    assert revoke(api,[a,"0"*32]).status_code==404
    assert status(api,[a]).json()["data"]

def test_explicit_confirmation(api):
    _,_,a,*_=api
    assert revoke(api,[a],False).status_code==403
    assert revoke(api,[a],1).status_code==422
    assert status(api,[a]).json()["data"]

def test_duplicate_ids(api):
    _,_,a,*_=api
    assert status(api,[a,a]).status_code==422
    assert revoke(api,[a,a]).status_code==422

def test_policy_separate_actions(api):
    _,_,a,_,_,denied=api
    denied.add("batch-revoke")
    assert revoke(api,[a]).status_code==403
    assert status(api,[a]).status_code==200
    denied.add("batch-status")
    assert status(api,[a]).status_code==403

def test_selection_bounds(api):
    _,_,a,*_=api
    assert status(api,[]).status_code==422
    assert status(api,[a]*101).status_code==422

def test_invalid_identity(api):
    assert revoke(api,["bad"]).status_code==422

def test_unknown_fields_and_unauthenticated(api):
    c,h,a,*_=api
    assert c.post(PATH+"status",headers=h,json={"identities":[a],"owner":2}).status_code==422
    assert c.post(PATH+"status",json={"identities":[a]}).status_code==401
