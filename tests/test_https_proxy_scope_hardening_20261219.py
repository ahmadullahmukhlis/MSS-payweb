import pytest
from pyweb import deployment_proxy_https_enforcement as m
import asyncio
def scope(**kw):return {"type":"http","scheme":"https","path":"/","method":"GET",**kw}

def test_validate_exemptions():
    with pytest.raises(ValueError):m.validate_exemptions(["/admin"])

def test_secure_scheme():
    assert m.secure_scheme(scope())

def test_health_exempt():
    assert not m.health_exempt(scope(path="/health/live",method="POST"),{"/health/live"})

def test_scheme_decision():
    assert m.scheme_decision(scope(scheme="http"),set())=="denied"

def test_https_required_response():
    assert m.https_required_response().headers["cache-control"]=="no-store"

def test_StrictHTTPS():
    seen=[]
    async def app(*a):raise AssertionError("unexpected upstream")
    async def send(message):seen.append(message)
    asyncio.run(m.StrictHTTPS(app)(scope(type="websocket",scheme="ws"),None,send))
    assert seen==[{"type":"websocket.close","code":1008}]

def test_install_strict_https():
    from fastapi import FastAPI
    a=FastAPI();assert m.install_strict_https(a) is a

def test_scope_report():
    assert m.scope_report([scope(),scope(scheme="http")])=={"secure":1,"denied":1}

def test_require_secure_scopes():
    with pytest.raises(RuntimeError):m.require_secure_scopes([scope(scheme="http")])

def test_exemption_changes():
    assert m.exemption_changes([],["/health/live"])["added"]==("/health/live",)
