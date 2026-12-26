from fastapi import FastAPI,Depends
from fastapi.testclient import TestClient
from pyweb.http_bearer_token_parser import bearer_authorized_dependency

def test_sync_authorization():
    app=FastAPI()
    def resolve(token):
        return {"role":token} if token in ("admin","viewer") else None
    dependency=bearer_authorized_dependency(resolve,lambda user:user["role"]=="admin",realm="API")
    @app.get("/admin")
    def route(user=Depends(dependency)):
        return user
    client=TestClient(app)
    assert client.get("/admin").status_code==401
    assert client.get("/admin",headers={"Authorization":"Bearer invalid"}).headers["www-authenticate"]=='Bearer realm="API"'
    assert client.get("/admin",headers={"Authorization":"Bearer viewer"}).status_code==403
    assert client.get("/admin",headers={"Authorization":"Bearer admin"}).json()=={"role":"admin"}
