from datetime import datetime,timezone
from fastapi import FastAPI,APIRouter
from fastapi.testclient import TestClient
from pyweb.api_versioned_routers import VersionedAPI,sunset_header
import pytest

def test_versions():
    app=FastAPI()
    router=APIRouter()
    @router.get("/status")
    def status():return {"ok":True}
    versions=VersionedAPI(app)
    versions.include(1,router,sunset=datetime(2030,1,1,tzinfo=timezone.utc))
    assert TestClient(app).get("/api/v1/status").json()=={"ok":True}
    assert "Sunset" in sunset_header(app,"/api/v1/status")
    assert sunset_header(app,"/api/v10/status")=={}
    with pytest.raises(ValueError):versions.include(1,router)
