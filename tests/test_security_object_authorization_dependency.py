from fastapi import FastAPI,Depends
from fastapi.testclient import TestClient
from pyweb.database import Database
from pyweb.auth import Auth
from pyweb.security_object_authorization_dependency import authorized_object
def test_policy():
    auth=Auth(Database("sqlite://"))
    app=FastAPI()
    app.dependency_overrides[auth.current_user]=lambda:{"id":1}
    @app.get("/{id}")
    def show(obj=Depends(authorized_object(auth,lambda s,i:{"owner":i},lambda user,obj:user["id"]==obj["owner"]))):return obj
    c=TestClient(app)
    assert c.get("/1").json()=={"owner":1}
    assert c.get("/2").status_code==404
