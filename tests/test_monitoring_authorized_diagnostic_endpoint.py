from types import SimpleNamespace
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pyweb.monitoring_authorized_diagnostic_endpoint import diagnostics_router
def test_endpoint():
    app=FastAPI()
    auth=SimpleNamespace(current_user=lambda:{"id":1})
    calls=[]
    def collect():
        calls.append(1)
        return {"active":3}
    app.include_router(diagnostics_router(auth,collect,lambda u:u["id"]==2))
    c=TestClient(app)
    assert c.get("/operations/diagnostics").status_code==403
    assert not calls
    app.dependency_overrides[auth.current_user]=lambda:{"id":2}
    assert c.get("/operations/diagnostics").json()=={"active":3}
    assert c.get("/operations/diagnostics").headers["cache-control"]=="no-store"
