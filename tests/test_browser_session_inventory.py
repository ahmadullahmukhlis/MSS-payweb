import time
from types import SimpleNamespace
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pyweb.database import Database
from pyweb.auth import User
from pyweb.security import BrowserSession,Sessions,digest
from pyweb.auth_guards import AuthManager,SessionGuard
from pyweb.browser_session_inventory import install_browser_session_inventory

P="/api/account/session-inventory"
RAW="a"*43
OTHER="b"*43
EXPIRED="c"*43
CSRF="x"*43
H={"X-Recent":"yes","X-CSRF-Token":CSRF}

@pytest.fixture
def client():
    db=Database("sqlite://")
    User.__table__.metadata.create_all(db.engine,tables=[User.__table__,BrowserSession.__table__])
    now=int(time.time())
    with db.transaction() as s:
        s.add_all([User(id=i,email=f"{i}@example.test",password_hash="unused") for i in (1,2)])
        s.flush()
        for raw,owner,expiry in ((RAW,1,now+600),(OTHER,1,now+600),(EXPIRED,1,now-10),("d"*43,2,now+600)):
            s.add(BrowserSession(digest=digest(raw),user_id=owner,csrf=digest(CSRF),expires=expiry))
    sessions=Sessions(db,secure=False,cookie="session")
    guards=AuthManager(default="web").register("web",SessionGuard(sessions))
    auth=SimpleNamespace(db=db,sessions=sessions,guards=guards,
        recent_auth=SimpleNamespace(status=lambda request,user:{"confirmed":request.headers.get("X-Recent")=="yes"}))
    app=FastAPI()
    assert install_browser_session_inventory(app,auth,signing_key=b"k"*32,authorize=lambda user,action:True)
    assert not install_browser_session_inventory(app,auth,signing_key=b"k"*32,authorize=lambda user,action:True)
    with TestClient(app) as c:
        c.cookies.set("session",RAW)
        yield c
    db.dispose()

def test_inventory_counts_and_cursor(client):
    assert client.get(P+"/counts").json()=={"total":3,"active":2,"expired":1,"other_active":1}
    first=client.get(P+"/sessions?limit=1").json()
    assert first["next_after"]
    second=client.get(P+"/sessions",params={"after":first["next_after"]}).json()
    assert len(second["data"])==1 and second["next_after"] is None
    assert client.get(P+"/sessions",params={"after":first["next_after"],"state":"expired"}).status_code==422
    assert len(client.get(P+"/sessions?state=expired").json()["data"])==1
    assert client.get(P+"/counts",headers={"Authorization":"Bearer bad"}).status_code==401

def test_revocation_protects_current_and_is_atomic(client):
    rows=client.get(P+"/sessions").json()["data"]
    current=next(r["handle"] for r in rows if r["current"])
    other=next(r["handle"] for r in rows if not r["current"])
    path=P+"/revoke-selection"
    assert client.post(path,json={"handles":[other],"confirmed":True}).status_code==403
    assert client.post(path,json={"handles":[other],"confirmed":True},headers={"X-CSRF-Token":CSRF}).status_code==403
    assert client.post(path,json={"handles":[current],"confirmed":True},headers=H).status_code==422
    assert client.post(path,json={"handles":[other,other],"confirmed":True},headers=H).status_code==422
    assert client.post(path,json={"handles":[other],"confirmed":True},headers=H).json()=={"revoked":1}
    assert client.post(path,json={"handles":[other],"confirmed":True},headers=H).status_code==409
    assert client.get(P+"/counts").json()["active"]==1

def test_handle_binding_and_cleanup(client):
    other=next(r["handle"] for r in client.get(P+"/sessions").json()["data"] if not r["current"])
    client.cookies.set("session",OTHER)
    assert client.post(P+"/revoke-selection",json={"handles":[other],"confirmed":True},headers=H).status_code==422
    client.cookies.set("session",RAW)
    assert client.post(P+"/prune-expired",headers=H).json()=={"removed":1,"more":False}
    assert client.post(P+"/revoke-others",json={"confirmed":True},headers=H).json()=={"revoked":1}
    assert client.get(P+"/counts").json()["total"]==1
    client.cookies.set("session","d"*43)
    assert client.get(P+"/counts").json()["total"]==1

def test_snapshot_combines_counts_and_page(client):
    first=client.get(P+"/snapshot?limit=1").json()
    assert first["counts"]=={"total":3,"active":2,"expired":1,"other_active":1}
    assert len(first["data"])==1 and first["next_after"]
    cursor=first["next_after"]
    second=client.get(P+"/snapshot",params={"after":cursor}).json()
    assert second["counts"]==first["counts"] and len(second["data"])==1 and second["next_after"] is None
    assert client.get(P+"/snapshot",params={"after":cursor,"state":"expired"}).status_code==422
    expired=client.get(P+"/snapshot?state=expired").json()
    assert expired["counts"]==first["counts"] and len(expired["data"])==1 and not expired["data"][0]["active"]
    assert client.post(P+"/prune-expired",headers=H).json()["removed"]==1
    empty=client.get(P+"/snapshot?state=expired").json()
    assert empty["data"]==[] and empty["next_after"] is None and empty["counts"]["expired"]==0
    assert client.get(P+"/snapshot",headers={"Authorization":"Bearer bad"}).status_code==401
    client.cookies.set("session","d"*43)
    assert client.get(P+"/snapshot").json()["counts"]["total"]==1
    assert client.get(P+"/snapshot",params={"after":cursor}).status_code==422


def test_inventory_rejects_ambiguous_or_invalid_cookie(client):
    for cookie in (f"session={RAW}; session={OTHER}", "session=short", f"session={EXPIRED}"):
        response=client.get(P+"/counts",headers={"Cookie":cookie})
        assert response.status_code==401,response.text
    assert client.get(P+"/counts").status_code==200

def test_revocation_rejects_invalid_csrf_and_rolls_back_partial_selection(client):
    rows=client.get(P+"/sessions?state=all").json()["data"]
    other=next(r["handle"] for r in rows if r["active"] and not r["current"])
    expired=next(r["handle"] for r in rows if not r["active"])
    path=P+"/revoke-selection"
    assert client.post(path,json={"handles":[other],"confirmed":True},
                       headers={"X-Recent":"yes","X-CSRF-Token":"z"*43}).status_code==403
    assert client.get(P+"/counts").json()["total"]==3
    assert client.post(path,json={"handles":[other],"confirmed":True},headers=H).status_code==200
    assert client.post(path,json={"handles":[expired,other],"confirmed":True},headers=H).status_code==409
    assert client.get(P+"/counts").json()=={"total":2,"active":1,"expired":1,"other_active":0}
