import pytest
from fastapi import FastAPI,Depends
from fastapi.testclient import TestClient
from pyweb import Database
from pyweb.auth import User
from pyweb.authorization import Authorization,Role,Permission,RoleGrant,UserRole
def test_rbac():
    db=Database("sqlite://")
    for model in (User,Role,Permission,RoleGrant,UserRole):model.__table__.create(db.engine)
    with db.transaction() as s:s.add(User(id=1,email="u@example.org",password_hash="unused"))
    a=Authorization(db)
    a.create_role("editor");a.create_permission("post.read");a.create_permission("post.write")
    a.grant("editor","post.read");a.assign(1,"editor")
    assert a.roles(1)==["editor"]
    assert a.permissions(1)==["post.read"]
    assert a.allows(1,"post.read")
    assert not a.allows_all(1,"post.read","post.write")
    assert a.allows_any(1,"post.read","post.write")
    class Auth:
        def current_user(self):return {"id":1}
    app=FastAPI()
    @app.get("/")
    def read(user=Depends(a.require(Auth(),"post.read"))):return user
    client=TestClient(app)
    assert client.get("/").status_code==200
    assert a.revoke("editor","post.read")
    assert client.get("/").status_code==403
    assert a.unassign(1,"editor")
    assert a.roles(1)==[]
    with pytest.raises(ValueError):a.allows_all(1)
    db.engine.dispose()
