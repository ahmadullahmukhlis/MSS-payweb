from fastapi import FastAPI,Depends
from fastapi.testclient import TestClient
from pyweb.tenant_authorization_dependency import require_tenant

def test_membership():
    app=FastAPI()
    dependency=require_tenant(lambda:"alice",lambda user,tenant:tenant=="one")
    @app.get("/tenants/{tenant_id}")
    def read(tenant=Depends(dependency)):return {"tenant":tenant}
    client=TestClient(app)
    assert client.get("/tenants/one").json()=={"tenant":"one"}
    assert client.get("/tenants/two").status_code==403
