from types import SimpleNamespace
import pytest
from fastapi import FastAPI,Header,HTTPException
from fastapi.testclient import TestClient
from pyweb import Database
from pyweb.auth import User
from pyweb.authorization import Role,Permission,RoleGrant,UserRole
from pyweb.direct_authorization import UserPermission
from pyweb.direct_permission_api import install_direct_permissions

P="/api/account/direct-access"
@pytest.fixture
def setup(tmp_path):
    db=Database("sqlite:///"+str(tmp_path/"permissions.db"))
    for model in (User,Role,Permission,RoleGrant,UserRole,UserPermission):model.__table__.create(db.engine)
    with db.transaction() as s:s.add_all([User(id=i,email=f"{i}@example.test",password_hash="unused") for i in (1,2)])
    def current(x_user:int=Header(0)):
        if x_user not in (1,2):raise HTTPException(401)
        return {"id":x_user}
    def recent(x_user:int=Header(0),x_recent:str=Header("")):
        if x_recent!="yes":raise HTTPException(403)
        return current(x_user)
    auth=SimpleNamespace(db=db,current_user=current,recent_user=recent)
    app=FastAPI();policy=lambda user,action,target:user["id"]==1
    service=install_direct_permissions(app,auth,authorize=policy)
    service.create_roles(["editor"]);service.create_permissions(["read","write","export"])
    service.grant_many("editor",["read","write"]);service.assign(2,"editor")
    service.grant_direct(2,["export"])
    yield app,auth,service,policy
    db.dispose()

def test_owner_pages_and_sources(setup):
    app,_,_,_=setup
    with TestClient(app) as c:
        h={"X-User":"2"}
        assert c.get(P+"/permissions?limit=2",headers=h).json()=={"data":["export","read"],"next_after":"read"}
        assert c.get(P+"/permissions?after=read",headers=h).json()["data"]==["write"]
        assert c.get(P+"/direct",headers=h).json()["data"]==["export"]
        assert c.get(P+"/sources/read",headers=h).json()=={"direct":False,"roles":["editor"],"allowed":True}
        assert c.post(P+"/check",headers=h,json={"permissions":["export","absent"]}).json()=={"decisions":{"absent":False,"export":True},"all":False,"any":True}
        assert c.get(P+"/permissions").status_code==401
        assert c.post(P+"/check",headers=h,json={"permissions":["read","read"]}).status_code==422

def test_admin_policy_and_mutation(setup):
    app,_,service,_=setup
    with TestClient(app) as c:
        owner={"X-User":"1","X-Recent":"yes"};other={"X-User":"2","X-Recent":"yes"}
        path=P+"/users/2"
        assert c.get(path+"/direct",headers=owner).json()["data"]==["export"]
        assert c.get(path+"/effective",headers=other).status_code==403
        assert c.get(path+"/sources/read",headers=owner).json()["allowed"]
        assert c.post(path+"/check",headers=owner,json={"permissions":["export"]}).json()["all"]
        data={"permissions":["read"],"confirmed":True}
        assert c.post(path+"/grant",headers={"X-User":"1"},json=data).status_code==403
        assert c.post(path+"/grant",headers=other,json=data).status_code==403
        assert c.post(path+"/grant",headers=owner,json=data).json()["added"]==["read"]
        assert c.put(path+"/sync",headers=owner,json={"permissions":[],"confirmed":False}).status_code==403
        assert c.put(path+"/sync",headers=owner,json={"permissions":["unknown"],"confirmed":True}).status_code==422
        assert service.direct_permissions(2)==("export","read")
        assert c.post(path+"/revoke",headers=owner,json=data).json()["removed"]==["read"]
        assert c.put(path+"/sync",headers=owner,json={"permissions":[],"confirmed":True}).json()["removed"]==["export"]
        assert service.permissions(2)==["read","write"]

def test_self_only_and_repeat_install(setup):
    app,auth,service,policy=setup
    assert install_direct_permissions(app,auth,authorize=policy) is service
    with pytest.raises(ValueError):install_direct_permissions(app,auth)
    other=FastAPI();install_direct_permissions(other,auth)
    assert TestClient(other).get(P+"/users/2/direct",headers={"X-User":"1"}).status_code==404
