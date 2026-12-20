import pytest
from pyweb import auth_account_security_summary as m
from types import SimpleNamespace
from contextlib import nullcontext
from fastapi import FastAPI
from fastapi.testclient import TestClient
def auth():
    s=SimpleNamespace(get=lambda *a:SimpleNamespace(verified=1,mfa_secret="secret"),scalars=lambda q:iter(["github"]))
    return SimpleNamespace(db=SimpleNamespace(transaction=lambda:nullcontext(s)),current_user=lambda:{"id":1})

def test_validate_account_id():
    with pytest.raises(ValueError):m.validate_account_id(True)

def test_security_flags():
    assert m.security_flags(None)=={"email_verified":False,"mfa_enabled":False}

def test_provider_inventory():
    assert m.provider_inventory(["github","google","github"])==("github","google")

def test_load_security_summary():
    assert m.load_security_summary(auth(),1)["social_providers"]==["github"]

def test_validate_requirements():
    with pytest.raises(ValueError):m.validate_requirements(email=1)

def test_missing_controls():
    assert m.missing_controls({"email_verified":True})==("mfa_enabled",)

def test_posture_report():
    assert m.posture_report(m.load_security_summary(auth(),1))["meets_policy"]

def test_require_posture():
    with pytest.raises(PermissionError):m.require_posture({"social_providers":[]})

def test_authorized_posture():
    with pytest.raises(PermissionError):m.authorized_posture(None,1,actor=1,authorize=lambda *a:False)

def test_posture_router():
    a=FastAPI();a.include_router(m.posture_router(auth()));r=TestClient(a).get("/auth/security/posture");assert r.status_code==200 and r.headers["cache-control"]=="no-store" and r.json()["meets_policy"]
