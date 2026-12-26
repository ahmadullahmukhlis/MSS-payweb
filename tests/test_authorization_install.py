from types import SimpleNamespace
import pytest
from fastapi import FastAPI,Header,HTTPException
from fastapi.testclient import TestClient
from pyweb.auth import User
from pyweb.authorization import Role,Permission,RoleGrant,UserRole,Authorization
from pyweb.database import Database
from pyweb.authorization_install import install_authorization

@pytest.fixture
def auth():
    db=Database("sqlite:///:memory:")
    User.__table__.metadata.create_all(db.engine,tables=[User.__table__,Role.__table__,Permission.__table__,RoleGrant.__table__,UserRole.__table__])
    with db.transaction() as s:
        s.add_all([User(id=i,email=f"{i}@example.test",password_hash="unused") for i in (1,2)])
    service=Authorization(db)
    service.create_roles(["editor","reviewer"])
    service.create_permissions(["read","write"])
    service.grant_many("editor",["read","write"])
    service.grant_many("reviewer",["read"])
    service.assign_many(1,["editor","reviewer"])
    def current(x_user:int=Header(1)):
        return {"id":x_user}
    def recent(x_confirmed:str=Header("")):
        if x_confirmed!="yes":raise HTTPException(403,"Confirmation required")
        return {"id":1}
    yield SimpleNamespace(db=db,current_user=current,recent_user=recent)
    db.dispose()

def test_self_service(auth):
    app=FastAPI()
    assert install_authorization(app,auth)
    assert not install_authorization(app,auth)
    c=TestClient(app)
    assert c.get("/api/account/access/roles?limit=1").json()=={"data":["editor"],"next_after":"editor"}
    assert c.get("/api/account/access/roles?after=editor").json()["data"]==["reviewer"]
    assert c.get("/api/account/access/permissions").json()["data"]==["read","write"]
    assert c.get("/api/account/access/permissions",headers={"X-User":"2"}).json()["data"]==[]
    assert c.post("/api/account/access/check",json={"permissions":["read","unknown"]}).json()=={"decisions":{"read":True,"unknown":False},"all":False,"any":True}
    assert c.post("/api/account/access/check",json={"permissions":["read","read"]}).status_code==422
    assert c.get("/api/account/authorization/roles").status_code==404
    assert c.post("/api/account/authorization-admin/roles",json={"names":["new"]}).status_code==404

def test_opt_in_admin(auth):
    app=FastAPI()
    install_authorization(app,auth,prefix="/internal",inventory_policy=lambda u,a,t:u["id"]==1,mutation_policy=lambda u,a,t:a=="roles.create")
    c=TestClient(app)
    assert c.get("/internal/account/authorization/roles").status_code==200
    assert c.get("/internal/account/authorization/roles",headers={"X-User":"2"}).status_code==403
    assert c.post("/internal/account/authorization-admin/roles",json={"names":["new"]}).status_code==403
    assert c.post("/internal/account/authorization-admin/roles",json={"names":["new"]},headers={"X-Confirmed":"yes"}).status_code==201
    assert c.delete("/internal/account/authorization-admin/roles/editor",headers={"X-Confirmed":"yes"}).status_code==403

def test_invalid_configuration(auth):
    with pytest.raises(ValueError):install_authorization(FastAPI(),auth,prefix="/bad/")
    with pytest.raises(TypeError):install_authorization(FastAPI(),auth,inventory_policy=True)
    del auth.recent_user
    app=FastAPI()
    with pytest.raises(ValueError):install_authorization(app,auth,mutation_policy=lambda *a:True)
    assert TestClient(app).get("/api/account/access/roles").status_code==404
