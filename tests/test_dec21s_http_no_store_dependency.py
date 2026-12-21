import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from starlette.responses import Response
from pyweb import http_no_store_dependency as n
def test_audit(): assert n.no_store_audit({"Cache-Control":"private, no-store","ETag":"x"})["conflicting"]==("etag",)
def test_compliant(): assert n.no_store_compliant(n.no_store_headers()) and not n.no_store_compliant({"Cache-Control":"public,no-store"})
def test_require():
    with pytest.raises(ValueError): n.no_store_require_compliant(Response())
def test_status(): assert n.no_store_status(Response(status_code=401)).headers["cache-control"]=="private, no-store"
def test_path():
    p=n.no_store_path_predicate(["/account"]);assert p({"path":"/account/x"}) and not p({"path":"/accounts"})
def test_method(): assert n.no_store_method_predicate(["POST"])({"method":"POST"})
def test_any(): assert n.no_store_any(lambda s:False,lambda s:True)({})
def test_all(): assert not n.no_store_all(lambda s:False,lambda s:True)({})
def test_install():
    app=FastAPI()
    @app.get("/private")
    def route(): return {"ok":True}
    n.no_store_install(app,predicate=n.no_store_path_predicate(["/private"]))
    assert TestClient(app).get("/private").headers["cache-control"]=="private, no-store"
def test_empty(): assert n.no_store_empty().status_code==204 and n.no_store_compliant(n.no_store_empty().headers)
