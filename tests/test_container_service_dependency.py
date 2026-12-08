from fastapi import Depends
from fastapi.testclient import TestClient
from pyweb.core import Application
from pyweb.container_service_dependency import resolve_service

def test_resolution():
    app=Application()
    app.container.bind("service",lambda c:object(),scoped=True)
    @app.get("/")
    def endpoint(request_service=Depends(resolve_service("service"))):
        return {"resolved":request_service is not None}
    assert TestClient(app).get("/").json()=={"resolved":True}
