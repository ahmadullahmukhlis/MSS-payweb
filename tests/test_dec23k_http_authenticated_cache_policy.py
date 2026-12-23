import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from starlette.responses import Response
from pyweb.http_authenticated_cache_policy import *
def test_names():
    assert cache_credential_names(["Authorization"])=={b"authorization"}
    with pytest.raises(ValueError):cache_credential_names(["bad\n"])
def test_inventory():
    with pytest.raises(ValueError):cache_headers_inventory([(b"a",b"b")]*2,maximum=1)
def test_credentials():
    assert credential_request({"type":"http","headers":[(b"Authorization",b"Bearer x")]})
    assert not credential_request({"type":"http","headers":[]})
def test_cookie():
    assert sets_session_cookie([(b"Set-Cookie",b"sid=x")])
def test_reason():
    assert cache_private_reason({"type":"http"},[(b"set-cookie",b"x=y")])=="set-cookie"
def test_headers():
    result=cache_guard_headers([(b"ETag",b'"x"'),(b"Set-Cookie",b"sid=x")])
    assert (b"Set-Cookie",b"sid=x") in result
    assert cache_guard_report(result)["protected"]
def test_message():
    m={"type":"http.response.start","headers":[(b"cache-control",b"public")]}
    assert cache_guard_message({"type":"http","headers":[]},m) is m
    assert cache_guard_report(cache_guard_message({"type":"http","headers":[(b"cookie",b"x=y")]},m)["headers"])["protected"]
def test_report():
    assert not cache_guard_report([(b"cache-control",b"private, no-store"),(b"etag",b"x")])["protected"]
def test_middleware():
    app=FastAPI()
    @app.get("/")
    def home():return Response("ok",headers={"Cache-Control":"public, max-age=60","ETag":'"x"'})
    @app.get("/session")
    def session(): 
        response=Response("ok");response.set_cookie("sid","test");return response
    c=TestClient(AuthenticatedCacheGuard(app))
    assert c.get("/").headers["cache-control"]=="public, max-age=60"
    r=c.get("/",headers={"Authorization":"Bearer x"})
    assert r.headers["cache-control"]=="private, no-store" and "etag" not in r.headers
    assert c.get("/session").headers["cache-control"]=="private, no-store"
def test_install():
    app=FastAPI()
    assert install_authenticated_cache_guard(app) is app
