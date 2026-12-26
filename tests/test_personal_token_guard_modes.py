from types import SimpleNamespace
import pytest
from fastapi import FastAPI,Depends,Header,HTTPException
from fastapi.testclient import TestClient
from pyweb.auth import User
from pyweb.database import Database
from pyweb.personal_tokens import PersonalToken
from pyweb.personal_token_install import install_personal_access

@pytest.fixture
def setup():
    db=Database("sqlite://")
    User.__table__.metadata.create_all(db.engine,tables=[User.__table__,PersonalToken.__table__])
    with db.transaction() as s:s.add(User(id=1,email="owner@example.test",password_hash="unused"))
    def current(x_user:str=Header("")):
        if not x_user:raise HTTPException(401,"Authentication required")
        return {"id":1}
    auth=SimpleNamespace(db=db,current_user=current,recent_user=current)
    yield auth
    db.dispose()

def test_guard_modes(setup):
    app=FastAPI()
    registry=install_personal_access(app,setup,allowed=["read","write"],authorize=lambda *a:True,
        guards={"either":{"mode":"any","abilities":["read","write"]},"both":{"mode":"all","abilities":["read","write"]},"legacy":["read"]})
    @app.get("/either")
    def either(user=Depends(registry.require("either"))):return user
    @app.get("/both")
    def both(user=Depends(registry.require("both"))):return user
    @app.get("/legacy")
    def legacy(user=Depends(registry.require("legacy"))):return user
    c=TestClient(app)
    token=registry.service.issue({"id":1},"Client",["read"])["token"]
    h={"Authorization":"Bearer "+token}
    assert c.get("/either",headers=h).status_code==200
    assert c.get("/both",headers=h).status_code==403
    assert c.get("/legacy",headers=h).status_code==200

@pytest.mark.parametrize("guard",[{"mode":"or","abilities":["read"]},{"mode":"any"},{"mode":"any","abilities":["unknown"]},{"mode":"all","abilities":[]},{"mode":"all","abilities":["read"],"extra":True}])
def test_invalid_guard_no_partial_install(setup,guard):
    app=FastAPI()
    with pytest.raises(ValueError):install_personal_access(app,setup,allowed=["read"],authorize=lambda *a:True,guards={"test":guard})
    assert TestClient(app).get("/api/account/personal-tokens").status_code==404

def test_private_responses_and_validation(setup):
    app=FastAPI()
    install_personal_access(app,setup,allowed=["read"],authorize=lambda *a:True)
    c=TestClient(app)
    p="/api/account/personal-tokens"
    for response in (c.get(p),c.post(p,headers={"X-User":"1"},json={"name":"x","abilities":[]}),c.get("/api/account/personal-token-lifecycle/counts")):
        assert response.status_code in (401,422)
        assert "no-store" in response.headers["cache-control"]
    response=c.post(p,headers={"X-User":"1"},json={"name":"Client","abilities":["read"]})
    assert response.status_code==201 and "no-store" in response.headers["cache-control"]
    assert c.get(p,headers={"X-User":"1"}).status_code==200
