import pytest
from pyweb import auth_browser_session_security_summary as m
from types import SimpleNamespace
from contextlib import nullcontext
from fastapi import FastAPI
from fastapi.testclient import TestClient
def auth():
    s=SimpleNamespace(get=lambda cls,uid:SimpleNamespace(verified=1,mfa_secret="secret"))
    return SimpleNamespace(db=SimpleNamespace(transaction=lambda:nullcontext(s)),sessions=SimpleNamespace(current=lambda:1,secure=True,ttl=3600,cookie="pyweb_session"))

def test_validate_uid():
    with pytest.raises(ValueError):m.validate_uid(0)

def test_session_security_flags():
    assert not m.session_security_flags(None)["mfa_enabled"]

def test_load_session_security():
    assert m.load_session_security(auth(),1)["mfa_enabled"]

def test_session_configuration():
    assert m.session_configuration(auth().sessions)["configured_ttl"]==3600

def test_validate_session_policy():
    with pytest.raises(ValueError):m.validate_session_policy(0,True,True)

def test_session_policy_gaps():
    assert m.session_policy_gaps({},{"secure_cookie":False,"configured_ttl":3600})==("secure_cookie","mfa_enabled","email_verified")

def test_session_posture():
    assert m.session_posture(auth(),1)["meets_policy"]

def test_require_session_posture():
    with pytest.raises(m.HTTPException):m.require_session_posture(auth(),1,max_ttl=60)

def test_session_posture_dependency():
    assert m.session_posture_dependency(auth())(1)==1

def test_session_posture_router():
    a=FastAPI();a.include_router(m.session_posture_router(auth()));r=TestClient(a).get("/auth/session/posture");assert r.json()["meets_policy"] and r.headers["cache-control"]=="no-store"
