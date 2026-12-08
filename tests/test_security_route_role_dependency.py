from fastapi import FastAPI,Depends
from fastapi.testclient import TestClient
from pyweb.auth import Auth
from pyweb.database import Database
from pyweb.security_route_role_dependency import require_role
def test_role():
    auth=Auth(Database("sqlite://"))
    app=FastAPI()
    app.dependency_overrides[auth.current_user]=lambda:{"id":1}
    @app.get("/")
    def index(user=Depends(require_role(auth,lambda s,u:["reader"],"admin"))):return user
    assert TestClient(app).get("/").status_code==403
