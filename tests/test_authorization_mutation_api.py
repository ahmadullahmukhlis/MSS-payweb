import pytest
from fastapi import FastAPI, Header, HTTPException
from fastapi.testclient import TestClient
from pyweb.database import Database
from pyweb.auth import User
from pyweb.authorization import Authorization,Role,Permission,RoleGrant,UserRole
from pyweb.authorization_mutation_api import authorization_mutation_router

P="/account/authorization-admin"
H={"X-Recent":"yes"}

@pytest.fixture
def setup():
    db=Database("sqlite:///:memory:")
    User.__table__.metadata.create_all(db.engine,tables=[User.__table__,Role.__table__,Permission.__table__,RoleGrant.__table__,UserRole.__table__])
    with db.transaction() as s:
        s.add_all([User(id=i,email=f"{i}@example.test",password_hash="unused") for i in (1,2)])
    service=Authorization(db)
    service.create_roles(["admin","editor"])
    service.create_permissions(["posts.read","posts.write"])
    def recent(x_recent:str=Header(""),x_user:int=Header(1)):
        if x_recent!="yes":raise HTTPException(403,"Recent authentication required")
        return {"id":x_user}
    calls=[]
    def policy(user,action,target):
        calls.append((action,target))
        return user["id"]==1 and not (action=="roles.delete" and target=="admin")
    app=FastAPI()
    app.include_router(authorization_mutation_router(service,recent,policy))
    with TestClient(app) as client:yield client,service,calls
    db.dispose()

def test_create_delete_roles_permissions(setup):
    c,s,calls=setup
    assert c.post(P+"/roles",json={"names":["reviewer","auditor"]},headers=H).status_code==201
    assert s.role_exists("reviewer")
    assert c.post(P+"/permissions",json={"names":["posts.publish"]},headers=H).status_code==201
    assert s.permission_exists("posts.publish")
    assert c.delete(P+"/roles/reviewer",headers=H).json()=={"deleted":True}
    assert c.delete(P+"/permissions/posts.publish",headers=H).json()=={"deleted":True}
    assert c.delete(P+"/roles/admin",headers=H).status_code==403
    assert s.role_exists("admin")

def test_grant_revoke_sync_permissions(setup):
    c,s,calls=setup
    assert c.post(P+"/roles/editor/grant",json={"names":["posts.read","posts.write"]},headers=H).status_code==200
    assert s.role_permissions("editor")==("posts.read","posts.write")
    assert c.post(P+"/roles/editor/revoke",json={"names":["posts.write"]},headers=H).json()=={"removed":1}
    assert c.put(P+"/roles/editor/permissions",json={"names":["posts.write"],"confirmed":False},headers=H).status_code==403
    assert c.put(P+"/roles/editor/permissions",json={"names":["posts.write"],"confirmed":True},headers=H).json()=={"added":["posts.write"],"removed":["posts.read"]}
    assert s.role_permissions("editor")==("posts.write",)

def test_assign_unassign_sync_roles(setup):
    c,s,calls=setup
    assert c.post(P+"/users/2/assign",json={"names":["admin","editor"]},headers=H).status_code==200
    assert s.roles(2)==["admin","editor"]
    assert c.post(P+"/users/2/unassign",json={"names":["admin"]},headers=H).json()=={"removed":1}
    assert c.put(P+"/users/2/roles",json={"names":[],"confirmed":True},headers=H).json()=={"added":[],"removed":["editor"]}
    assert s.roles(2)==[]
    assert ("users.assign",(2,("admin","editor"))) in calls

def test_fail_closed_and_atomic_validation(setup):
    c,s,calls=setup
    path=P+"/roles/editor/grant"
    assert c.post(path,json={"names":["posts.read"]}).status_code==403
    assert c.post(path,json={"names":["posts.read"]},headers={**H,"X-User":"2"}).status_code==403
    assert c.post(path,json={"names":["posts.read","unknown"]},headers=H).status_code==422
    assert s.role_permissions("editor")==()
    assert c.post(P+"/roles",json={"names":["fresh","admin"]},headers=H).status_code==409
    assert not s.role_exists("fresh")
    assert c.post(P+"/roles",json={"names":["same","same"]},headers=H).status_code==422
