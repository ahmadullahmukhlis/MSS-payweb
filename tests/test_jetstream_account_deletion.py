from types import SimpleNamespace
import pytest
from fastapi import FastAPI,Header,HTTPException
from fastapi.testclient import TestClient
from sqlalchemy import select
from pyweb.database import Database
from pyweb.auth import User,Token
from pyweb.teams import Team
from pyweb.jetstream_account_deletion import install_account_deletion

P="/api/account/deletion"
H={"X-Confirmed":"yes"}
@pytest.fixture
def setup():
    db=Database("sqlite:///:memory:")
    User.__table__.metadata.create_all(db.engine,tables=[User.__table__,Token.__table__,Team.__table__])
    with db.transaction() as s:
        s.add_all([User(id=i,email=f"{i}@example.test",password_hash="unused") for i in (1,2)])
        s.flush()
        s.add(Team(owner_id=2,name="Owned"))
    def current(x_user:int=Header(1)):return {"id":x_user}
    def recent(x_user:int=Header(1),x_confirmed:str=Header("")):
        if x_confirmed!="yes":raise HTTPException(403,"Confirmation required")
        return {"id":x_user}
    auth=SimpleNamespace(db=db,current_user=current,recent_user=recent,recent_auth=SimpleNamespace(binding=lambda r:r.headers.get("X-Binding","session-1")),sessions=SimpleNamespace(cookie="pyweb_session",secure=False))
    yield auth
    db.dispose()

def client(auth,cleanup=lambda s,uid:True,policy=lambda s,c,a:True):
    app=FastAPI()
    assert install_account_deletion(app,auth,signing_key=b"k"*32,authorize=policy,cleanup=cleanup)
    assert not install_account_deletion(app,auth,signing_key=b"k"*32,authorize=policy,cleanup=cleanup)
    return TestClient(app)

def payload(c):
    res=c.post(P+"/review",headers=H)
    assert res.status_code==200
    return {"email":res.json()["email"],"review":res.json()["review"],"confirmed":True}

def test_review_delete(setup):
    c=client(setup)
    assert c.get(P+"/eligibility").json()["eligible"] is True
    assert c.post(P+"/review").status_code==403
    data=payload(c)
    assert c.post(P+"/confirm",json=data).status_code==403
    assert c.post(P+"/confirm",json={**data,"confirmed":False},headers=H).status_code==403
    assert c.post(P+"/confirm",json={**data,"email":"different@example.test"},headers=H).status_code==409
    assert c.post(P+"/confirm",json=data,headers={**H,"X-Binding":"other"}).status_code==409
    res=c.post(P+"/confirm",json=data,headers=H)
    assert res.status_code==204 and "pyweb_session=" in res.headers["set-cookie"]
    with setup.db.transaction() as s:assert s.get(User,1) is None and s.get(User,2) is not None

def test_team_owner_cannot_delete(setup):
    c=client(setup)
    assert c.get(P+"/eligibility",headers={"X-User":"2"}).json()=={"eligible":False,"owned_teams":1,"reason":"transfer_owned_teams"}
    assert c.post(P+"/review",headers={**H,"X-User":"2"}).status_code==409
    data=payload(c)
    assert c.post(P+"/confirm",json=data,headers={**H,"X-User":"2"}).status_code==409

def test_cleanup_rolls_back(setup):
    def cleanup(s,uid):
        s.get(User,uid).email="changed@example.test"
        return False
    c=client(setup,cleanup=cleanup)
    assert c.post(P+"/confirm",json=payload(c),headers=H).status_code==409
    with setup.db.transaction() as s:assert s.get(User,1).email=="1@example.test"

def test_stale_review_and_policy(setup):
    c=client(setup)
    data=payload(c)
    with setup.db.transaction() as s:s.get(User,1).password_hash="new-hash"
    assert c.post(P+"/confirm",json=data,headers=H).status_code==409
    denied=client(setup,policy=lambda s,c,a:a=="review")
    assert denied.post(P+"/confirm",json=payload(denied),headers=H).status_code==403
