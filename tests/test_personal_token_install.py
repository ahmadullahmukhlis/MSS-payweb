from types import SimpleNamespace
import pytest
from fastapi import FastAPI,Depends,Header,HTTPException
from fastapi.testclient import TestClient
from pyweb.database import Database
from pyweb.auth import User
from pyweb.personal_tokens import PersonalToken
from pyweb.personal_token_install import install_personal_access

@pytest.fixture
def auth():
    db=Database("sqlite:///:memory:")
    User.__table__.metadata.create_all(db.engine,tables=[User.__table__,PersonalToken.__table__])
    with db.transaction() as s:s.add(User(id=1,email="owner@example.test",password_hash="unused"))
    def current():return {"id":1}
    def recent(x_confirmed:str=Header("")):
        if x_confirmed!="yes":raise HTTPException(403,"Confirmation required")
        return {"id":1}
    yield SimpleNamespace(db=db,current_user=current,recent_user=recent)
    db.dispose()

def policy(user,action,abilities):
    return abilities<=frozenset({"read"}) and action in ("list","issue","use","revoke")

def test_install_and_guard(auth):
    app=FastAPI()
    registry=install_personal_access(app,auth,allowed=["read","write"],authorize=policy,guards={"reader":["read"],"writer":["write"]})
    assert registry.names()==("reader","writer")
    @app.get("/read")
    def read(user=Depends(registry.require("reader"))):return user
    @app.get("/write")
    def write(user=Depends(registry.require("writer"))):return user
    c=TestClient(app)
    assert c.get("/api/account/personal-access/status").json()=={"enabled":True,"lifecycle":True,"abilities":["read"]}
    payload={"name":"Client","abilities":["read"]}
    assert c.post("/api/account/personal-tokens",json=payload).status_code==403
    created=c.post("/api/account/personal-tokens",json=payload,headers={"X-Confirmed":"yes"})
    assert created.status_code==201
    token=created.json()["token"]
    assert c.get("/read",headers={"Authorization":"Bearer "+token}).status_code==200
    assert c.get("/write",headers={"Authorization":"Bearer "+token}).status_code==403
    assert c.get("/read").status_code==401
    assert c.get("/api/account/personal-token-lifecycle/counts").json()["total"]==1
    with pytest.raises(ValueError):registry.require("missing")
    with pytest.raises(ValueError):install_personal_access(app,auth,allowed=["read"],authorize=policy)

def test_disabled_lifecycle_and_custom_prefix(auth):
    app=FastAPI()
    install_personal_access(app,auth,allowed=["read"],authorize=policy,lifecycle=False,prefix="/v2")
    c=TestClient(app)
    assert c.get("/v2/account/personal-access/status").json()["lifecycle"] is False
    assert c.get("/v2/account/personal-token-lifecycle/counts").status_code==404
    assert c.get("/api/account/personal-access/status").status_code==404

def test_invalid_install_leaves_routes_unmounted(auth):
    app=FastAPI()
    with pytest.raises(ValueError):install_personal_access(app,auth,allowed=["read"],authorize=policy,guards={"bad":["write"]})
    assert TestClient(app).get("/api/account/personal-access/status").status_code==404
    del auth.recent_user
    with pytest.raises(ValueError):install_personal_access(app,auth,allowed=["read"],authorize=policy)
