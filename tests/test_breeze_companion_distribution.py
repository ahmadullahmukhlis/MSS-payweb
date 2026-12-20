import importlib
from pathlib import Path
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
@pytest.fixture
def pkg(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1]/"packages/breeze/src"))
    return importlib.import_module("mss_pyweb_breeze")
def client(pkg,**kw):
    app=FastAPI();app.include_router(pkg.starter_router(**kw));return TestClient(app)
@pytest.mark.parametrize("path",["login","register","forgot","reset","verify"])
def test_pages(pkg,path):assert client(pkg).get("/breeze/"+path).status_code==200
def test_login_only(pkg):assert client(pkg,recovery=False).get("/breeze/register").status_code==404
def test_cache(pkg):assert client(pkg).get("/breeze/login").headers["cache-control"]=="no-store"
def test_csp(pkg):assert "frame-ancestors 'none'" in client(pkg).get("/breeze/login").headers["content-security-policy"]
def test_remote_prefix(pkg):
    with pytest.raises(ValueError):pkg.starter_router(api_prefix="https://example.org")
def test_invalid_option(pkg):
    with pytest.raises(ValueError):pkg.starter_router(recovery=1)
