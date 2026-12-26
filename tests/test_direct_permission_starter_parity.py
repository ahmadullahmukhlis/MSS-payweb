from types import SimpleNamespace
import pytest
from fastapi import FastAPI,Depends,Header,HTTPException
from fastapi.testclient import TestClient
from pyweb import Database
from pyweb.auth import User
from pyweb.authorization import Role,Permission,RoleGrant,UserRole
from pyweb.direct_authorization import DirectAuthorization,UserPermission
from pyweb.authorization_install import install_authorization
from pyweb.starter_account_services import AccountServices,install_starter_account_services

@pytest.fixture
def auth(tmp_path):
    db=Database("sqlite:///"+str(tmp_path/"roles.db"))
    for model in (User,Role,Permission,RoleGrant,UserRole,UserPermission):model.__table__.create(db.engine)
    with db.transaction() as s:s.add_all([User(id=n,email=f"{n}@example.test",password_hash="unused") for n in (1,2)])
    service=DirectAuthorization(db)
    service.create_roles(["editor"]);service.create_permissions(["read","export"])
    service.grant("editor","read");service.assign(1,"editor")
    service.grant_direct(1,["read","export"]);service.grant_direct(2,["export"])
    def current(x_user:int=Header(1)):
        if x_user not in (1,2):raise HTTPException(401)
        return {"id":x_user}
    yield SimpleNamespace(db=db,current_user=current)
    db.dispose()

def test_direct_mode_consistent(auth):
    app=FastAPI();policy=lambda u,a,t:u["id"]==1
    assert install_authorization(app,auth,direct=True,inventory_policy=policy)
    service=app.state.mss_authorization
    @app.get("/export")
    def export(user=Depends(service.require(auth,"export"))):return user
    c=TestClient(app);p="/api/account"
    assert c.get(p+"/access/permissions?limit=1").json()=={"data":["export"],"next_after":"export"}
    assert c.post(p+"/access/check",json={"permissions":["read","export"]}).json()["all"]
    assert c.get("/export").status_code==200
    assert c.get(p+"/authorization/permissions/export/users").json()["data"]==[1,2]
    assert c.get(p+"/authorization/permissions/read/users").json()["data"]==[1]
    assert c.get(p+"/authorization/users/2/permissions").json()["data"]==["export"]
    assert c.get(p+"/authorization/users/1/permissions/read/sources").json()=={"data":["editor"],"next_after":None,"direct":True}
    assert c.post(p+"/authorization/users/2/decisions",json={"permissions":["export","read"]}).json()["decisions"]=={"export":True,"read":False}
    assert c.get(p+"/authorization/users/1/permissions",headers={"X-User":"2"}).status_code==403
    assert c.get(p+"/access/permissions?after=!").status_code==422
    service.revoke_direct(1,["export"])
    assert c.get("/export").status_code==403
    assert not install_authorization(app,auth,direct=True,inventory_policy=policy)
    with pytest.raises(ValueError):install_authorization(app,auth,direct=False,inventory_policy=policy)

def test_starter_direct_permissions(auth):
    app=FastAPI()
    settings=AccountServices.from_env({"PYWEB_DIRECT_PERMISSIONS":"true","PYWEB_ACCOUNT_DISCOVERY":"true"})
    assert install_starter_account_services(app,auth,settings=settings)["direct_permissions"]
    c=TestClient(app);p="/api/account"
    assert c.get(p+"/access/permissions").json()["data"]==["export","read"]
    assert c.get(p+"/direct-access/direct").json()["data"]==["export","read"]
    assert c.get(p+"/capabilities").json()["direct_permissions"]
    assert c.get(p+"/direct-access/users/2/direct").status_code==404
    assert c.get(p+"/authorization/roles").status_code==404
