import pytest
from datetime import datetime,timezone,timedelta
from fastapi import FastAPI,APIRouter
from fastapi.testclient import TestClient
from pyweb.api_versioned_routers import *
T=datetime(2026,1,1,tzinfo=timezone.utc)
def p():return version_lifecycle_policy(1,deprecated_at=T,sunset=T+timedelta(days=1),replacement=2)
def test_policy():
    with pytest.raises(ValueError):version_lifecycle_policy(1,replacement=1)
def test_registry():
    with pytest.raises(ValueError):version_lifecycle_registry([p(),p()])
def test_state():assert version_lifecycle_state(p(),T)=="deprecated"
def test_headers():assert "Sunset" in version_lifecycle_headers(p(),T)
def test_path():assert version_lifecycle_path("/api/v12/items")==12 and version_lifecycle_path("/api/v12x") is None
def test_report():assert version_lifecycle_report([p()],T)=={1:"deprecated"}
def test_middleware():
    app=FastAPI()
    @app.get("/api/v1/items")
    def items():return []
    client=TestClient(version_lifecycle_middleware(app,[p()],clock=lambda:T+timedelta(days=2)))
    assert client.get("/api/v1/items").status_code==410
def test_install():
    app=FastAPI();api=VersionedAPI(app);api.include(1,APIRouter());version_lifecycle_install(api,[p()],clock=lambda:T)
    with pytest.raises(ValueError):version_lifecycle_install(api,[p()])
def test_active():assert version_lifecycle_active([p()],T-timedelta(days=1))==(1,)
def test_supported():
    from fastapi import HTTPException
    with pytest.raises(HTTPException):version_lifecycle_require_supported(p(),T+timedelta(days=2))
