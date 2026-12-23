import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from starlette.websockets import WebSocketDisconnect
from pyweb.maintenance import Maintenance
from pyweb.maintenance_asgi_policy import *
DOWN={"active":True,"retry_after":5}
@pytest.fixture
def marker(tmp_path):return Maintenance(tmp_path)
def test_path():
    assert maintenance_exempt_path("/ready")=="/ready"
    with pytest.raises(ValueError):maintenance_exempt_path("/../ready")
def test_exemptions():
    with pytest.raises(ValueError):maintenance_exemptions(["/a","/a"])
def test_validate():
    assert maintenance_validate_state(DOWN)==DOWN
def test_scope():
    paths=maintenance_exemptions(["/ready"])
    assert maintenance_scope_exempt({"type":"http","method":"GET","path":"/ready"},paths)
    assert not maintenance_scope_exempt({"type":"http","method":"POST","path":"/ready"},paths)
    assert not maintenance_scope_exempt({"type":"http","method":"GET","path":"/ready","raw_path":b"/%72eady"},paths)
def test_state(marker):
    marker.down(5);assert maintenance_state(marker)==DOWN
def test_headers():
    assert maintenance_response_headers(DOWN)["Retry-After"]=="5"
def test_unavailable():
    assert maintenance_unavailable(DOWN,"HEAD").body==b""
def test_readiness(marker):
    assert maintenance_readiness(marker).status_code==200
    marker.down();assert maintenance_readiness(marker).status_code==503
def test_gate(marker):
    app=FastAPI()
    @app.get("/")
    def home():return {"ok":True}
    app.include_router(maintenance_readiness_router(marker))
    client=TestClient(MaintenanceGate(app,marker,exempt=["/ready"]))
    assert client.get("/").status_code==200
    marker.down(5)
    assert client.get("/").status_code==503
    assert client.get("/ready").status_code==503
    marker.up();assert client.get("/").status_code==200
def test_websocket(marker):
    app=FastAPI();marker.down()
    with pytest.raises(WebSocketDisconnect) as error:
        with TestClient(MaintenanceGate(app,marker)).websocket_connect("/ws"):pass
    assert error.value.code==1013
def test_router(marker):
    app=FastAPI();app.include_router(maintenance_readiness_router(marker))
    assert TestClient(app).head("/ready").status_code==200
