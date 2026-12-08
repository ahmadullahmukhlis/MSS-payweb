import pytest
from fastapi.testclient import TestClient
from pyweb.core import Application
from pyweb.config import Settings
from pyweb.http_cors_preflight_policy import CorsPolicyProvider

def test_policy():
    app=Application(settings=Settings(),providers=[CorsPolicyProvider(["https://app.example.org"],methods=["POST"],headers=["authorization"])])
    client=TestClient(app)
    headers={"origin":"https://app.example.org","access-control-request-method":"POST","access-control-request-headers":"authorization"}
    assert client.options("/api",headers=headers).status_code==200
    assert client.options("/api",headers={**headers,"origin":"https://evil.example.org"}).status_code==400
    with pytest.raises(ValueError):CorsPolicyProvider(["*"])
