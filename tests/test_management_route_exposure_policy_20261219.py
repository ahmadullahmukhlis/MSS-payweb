import pytest
from pyweb import deployment_sensitive_endpoint_exposure_audit as m
from fastapi import FastAPI
from starlette.routing import Mount
def app():
    a=FastAPI(docs_url=None,redoc_url=None,openapi_url=None)
    b=FastAPI()
    a.mount("/internal",b)
    return a

def test_validate_management_paths():
    with pytest.raises(ValueError):m.validate_management_paths(["/docs","/docs"])

def test_mounted_routes():
    assert any(r["path"]=="/internal/docs" for r in m.mounted_routes(app()))

def test_management_matches():
    assert len(m.management_matches(app()))==3

def test_validate_allowed():
    assert m.validate_allowed([])==()

def test_management_report():
    assert not m.management_report(app())["ready"]

def test_require_management_policy():
    with pytest.raises(RuntimeError):m.require_management_policy(app())

def test_opaque_mounts():
    a=FastAPI()
    async def opaque(scope,receive,send):pass
    a.mount("/opaque",opaque)
    assert m.opaque_mounts(a)==("/opaque",)

def test_require_auditable_mounts():
    assert m.require_auditable_mounts(app())

def test_exposure_changes():
    a=FastAPI(docs_url=None,redoc_url=None,openapi_url=None);assert len(m.exposure_changes(a,app())["added"])==3

def test_ManagementExposureGuard():
    a=FastAPI(docs_url=None,redoc_url=None,openapi_url=None);m.ManagementExposureGuard().boot(a)
