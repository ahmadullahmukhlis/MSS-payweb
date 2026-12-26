import pytest
from starlette.applications import Starlette
from starlette.testclient import TestClient
from pyweb.http_trusted_host_guard import host_authority_guard,StrictAuthorityGuard

def test_private_denial():
    app=Starlette()
    client=TestClient(host_authority_guard(app,["example.org"],[80]))
    response=client.get("/",headers={"host":"other.org"})
    assert response.status_code==400
    assert response.headers["cache-control"]=="no-store"
    with pytest.raises(TypeError):host_authority_guard(None,["example.org"],[80])
    with pytest.raises(ValueError):StrictAuthorityGuard(app,hosts="example.org",ports=[80],ip_addresses=["127.0.0.1"])
