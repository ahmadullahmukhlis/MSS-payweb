import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pyweb.frontend_client_error_envelope import install_validation_envelope
def client(**kw):
    app=FastAPI()
    @app.get("/x")
    def route(a:int,b:int):return a+b
    assert install_validation_envelope(app,**kw) is app
    return TestClient(app)
def test_status():assert client().get("/x").status_code==422
def test_code():assert client().get("/x").json()["code"]=="validation_failed"
def test_default():assert len(client().get("/x").json()["errors"])==2
def test_cap():assert len(client(maximum=1).get("/x").json()["errors"])==1
def test_total():assert client(maximum=1,include_summary=True).get("/x").json()["total_errors"]==2
def test_truncated():assert client(maximum=1,include_summary=True).get("/x").json()["truncated"] is True
def test_not_truncated():assert client(include_summary=True).get("/x").json()["truncated"] is False
def test_privacy():assert "secret-value" not in client().get("/x?a=secret-value").text
def test_cache():assert client().get("/x").headers["cache-control"]=="no-store"
def test_bad_limit():
    with pytest.raises(ValueError):install_validation_envelope(FastAPI(),maximum=True)
