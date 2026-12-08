from fastapi import FastAPI,Depends
from fastapi.testclient import TestClient
from pyweb.database import Database
from pyweb.auth import Auth,User
from pyweb.auth_password_confirmation_dependency import confirm_password
def test_confirmation():
    db=Database("sqlite://")
    User.__table__.create(db.engine)
    auth=Auth(db)
    with db.transaction() as s:uid=User.create(s,email="a@example.org",password_hash=auth.hasher.hash("example password")).id
    app=FastAPI()
    app.dependency_overrides[auth.current_user]=lambda:{"id":uid}
    @app.post("/")
    def endpoint(user=Depends(confirm_password(auth))):return user
    c=TestClient(app)
    assert c.post("/",json={"password":"bad"}).status_code==403
    assert c.post("/",json={"password":"example password"}).status_code==200
