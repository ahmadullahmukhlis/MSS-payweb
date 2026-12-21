import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from starlette.responses import Response
from pyweb.http_security_header_policy import SecurityHeaderPolicy as P,secure_header_message,security_header_middleware
def test_hsts(): assert P().with_hsts(10).hsts_seconds==10
def test_frame(): assert P().with_frame_options("SAMEORIGIN").frame_options=="SAMEORIGIN"
def test_referrer(): assert P().with_referrer_policy("same-origin").referrer_policy=="same-origin"
def test_dict(): assert P().as_dict()["hsts_seconds"]==0
def test_from_dict(): assert P.from_dict(P().as_dict())==P()
def test_apply(): assert P(hsts_seconds=10).apply(Response(),secure=True).headers["strict-transport-security"]=="max-age=10"
def test_audit(): assert "X-Frame-Options" in P().audit({})["missing"]
def test_require():
    assert P().require(P().headers())
    with pytest.raises(ValueError): P().require({})
def test_message():
    m=secure_header_message({"type":"http.response.start","headers":[(b"x-frame-options",b"bad")]},P())
    assert (b"x-frame-options",b"DENY") in m["headers"] and (b"x-frame-options",b"bad") not in m["headers"]
def test_middleware():
    app=FastAPI()
    @app.get("/")
    def route(): return {"ok":True}
    c=TestClient(security_header_middleware(app,P(hsts_seconds=10)),base_url="https://testserver")
    assert c.get("/").headers["strict-transport-security"]=="max-age=10"
