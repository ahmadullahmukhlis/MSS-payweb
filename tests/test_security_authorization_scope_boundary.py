from fastapi import FastAPI,Depends
from fastapi.testclient import TestClient
from pyweb.auth import Auth
from pyweb.database import Database
from pyweb.security_authorization_scope_boundary import require_scopes
def test_scope():
    auth=Auth(Database("sqlite://"))
    app=FastAPI()
    app.dependency_overrides[auth.current_user]=lambda:{"id":1}
    @app.get("/")
    def endpoint(user=Depends(require_scopes(auth,lambda s,u:["read"],"write"))):return user
    assert TestClient(app).get("/").status_code==403
