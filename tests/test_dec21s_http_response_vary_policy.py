import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from starlette.responses import Response
from pyweb import http_response_vary_policy as v
def test_scope_fields(): assert v.vary_scope_fields({"headers":[(b"accept",b"json")]},["Accept"])=={"accept":("json",)}
def test_message(): assert (b"vary",b"accept") in v.vary_asgi_message({"type":"http.response.start","headers":[]},["Accept"])["headers"]
def test_sensitive(): assert v.vary_scope_sensitive({"headers":[(b"cookie",b"a=1")]})
def test_private_message(): assert (b"cache-control",b"private, no-store") in v.vary_private_message({"type":"http.response.start","headers":[]})["headers"]
def app():
    a=FastAPI()
    @a.get("/")
    def route(): return {"ok":True}
    return a
def test_middleware(): assert TestClient(v.vary_middleware(app(),["Accept"])).get("/").headers["vary"]=="accept"
def test_sensitive_middleware(): assert TestClient(v.vary_sensitive_middleware(app())).get("/",headers={"Authorization":"Bearer test"}).headers["cache-control"]=="private, no-store"
def test_report(): assert v.vary_policy_report(Response(headers={"Vary":"Accept"}),["Origin"])["missing"]==("origin",)
def test_cookie(): assert v.vary_response_has_set_cookie(Response(headers={"Set-Cookie":"x=1"}))
def test_reusable(): assert not v.vary_response_reusable(Response(headers={"Vary":"Cookie"}),shared=True)
def test_apply(): assert v.vary_policy_apply(Response(),["Authorization"],shared=True).headers["cache-control"]=="private, no-store"
