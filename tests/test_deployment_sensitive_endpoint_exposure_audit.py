import pytest
from fastapi import FastAPI
from pyweb.deployment_sensitive_endpoint_exposure_audit import exposed_management_routes,require_hidden_management_routes
def test_exposure():
    assert "/docs" in exposed_management_routes(FastAPI())
    with pytest.raises(RuntimeError):require_hidden_management_routes(FastAPI())
    app=FastAPI(docs_url=None,redoc_url=None,openapi_url=None)
    assert exposed_management_routes(app)==[]
    require_hidden_management_routes(app)
