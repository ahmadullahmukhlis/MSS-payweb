import pytest
from fastapi import FastAPI, Header
from fastapi.testclient import TestClient
from pyweb.database import Database
from pyweb.auth import User
from pyweb.authorization import Authorization, Role, Permission, RoleGrant, UserRole
from pyweb.authorization_inventory_api import authorization_inventory_router

@pytest.fixture
def client():
    db=Database("sqlite:///:memory:")
    User.__table__.metadata.create_all(db.engine,tables=[User.__table__,Role.__table__,Permission.__table__,RoleGrant.__table__,UserRole.__table__])
    with db.transaction() as s:
        s.add_all([User(id=i,email=f"user{i}@example.test",password_hash="unused") for i in (1,2,3)])
        s.add_all([Role(name="admin"),Role(name="editor")])
        s.add_all([Permission(name="posts.read"),Permission(name="posts.write")])
        s.flush()
        s.add_all([RoleGrant(role="admin",permission="posts.read"),RoleGrant(role="admin",permission="posts.write"),RoleGrant(role="editor",permission="posts.read")])
        s.add_all([UserRole(user_id=1,role="admin"),UserRole(user_id=1,role="editor"),UserRole(user_id=2,role="editor")])
    def current(x_user: int = Header(1)):
        return {"id":x_user}
    app=FastAPI()
    app.include_router(authorization_inventory_router(Authorization(db),current,lambda user,action,target:user["id"]==1))
    with TestClient(app) as c:
        yield c
    db.dispose()

P="/account/authorization"
@pytest.mark.parametrize("path,expected",[
    ("/roles",["admin","editor"]),
    ("/permissions",["posts.read","posts.write"]),
    ("/roles/admin/permissions",["posts.read","posts.write"]),
    ("/permissions/posts.read/roles",["admin","editor"]),
    ("/roles/editor/users",[1,2]),
    ("/permissions/posts.read/users",[1,2]),
    ("/users/1/roles",["admin","editor"]),
    ("/users/1/permissions",["posts.read","posts.write"]),
    ("/users/1/permissions/posts.read/sources",["admin","editor"]),
])
def test_inventory(client,path,expected):
    res=client.get(P+path)
    assert res.status_code==200
    assert res.json()=={"data":expected,"next_after":None}
    assert res.headers["cache-control"]=="private, no-store"
    denied=client.get(P+path,headers={"X-User":"2"})
    assert denied.status_code==403

def test_decisions(client):
    res=client.post(P+"/users/2/decisions",json={"permissions":["posts.read","posts.write","unknown"]})
    assert res.json()=={"decisions":{"posts.read":True,"posts.write":False,"unknown":False}}
    assert client.post(P+"/users/2/decisions",json={"permissions":["posts.read","posts.read"]}).status_code==422
    assert client.post(P+"/users/2/decisions",json={"permissions":["posts.read"]},headers={"X-User":"2"}).status_code==403

def test_pagination(client):
    assert client.get(P+"/roles?limit=1").json()=={"data":["admin"],"next_after":"admin"}
    assert client.get(P+"/roles?limit=1&after=admin").json()=={"data":["editor"],"next_after":None}
    assert client.get(P+"/permissions/posts.read/users?limit=1").json()=={"data":[1],"next_after":1}
    assert client.get(P+"/permissions/posts.read/users?after=1").json()=={"data":[2],"next_after":None}

def test_missing_and_validation(client):
    assert client.get(P+"/roles/unknown/users").status_code==404
    assert client.get(P+"/users/999/roles").status_code==404
    assert client.get(P+"/roles?limit=101").status_code==422
    assert client.get(P+"/roles?after=INVALID").status_code==422
