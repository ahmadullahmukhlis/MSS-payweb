import pytest
from pyweb import auth_mfa_enrollment_status as m
from types import SimpleNamespace
from contextlib import nullcontext
from unittest.mock import patch
from fastapi import FastAPI
from fastapi.testclient import TestClient
def auth(enabled=True):
    s=SimpleNamespace(get=lambda *a:SimpleNamespace(mfa_secret="secret" if enabled else None))
    return SimpleNamespace(db=SimpleNamespace(transaction=lambda:nullcontext(s)),current_user=lambda:{"id":1})

def test_validate_user_id():
    with pytest.raises(ValueError):m.validate_user_id(True)

def test_validate_recovery_count():
    with pytest.raises(ValueError):m.validate_recovery_count(-1)

def test_mfa_snapshot():
    with patch.object(m.RecoveryCodes,"count",return_value=3):assert m.mfa_snapshot(auth(),1)["recovery_codes_remaining"]==3

def test_validate_minimum():
    with pytest.raises(ValueError):m.validate_minimum(0)

def test_recovery_readiness():
    assert m.recovery_readiness({"enabled":True,"recovery_codes_remaining":1})=="low"

def test_recovery_deficit():
    assert m.recovery_deficit({"enabled":True,"recovery_codes_remaining":0})==2

def test_mfa_readiness_report():
    assert m.mfa_readiness_report({"enabled":False,"recovery_codes_remaining":0})["recovery_deficit"] is None

def test_authorized_mfa_status():
    with pytest.raises(PermissionError):m.authorized_mfa_status(None,1,actor=1,authorize=lambda *a:False)

def test_mfa_status_change():
    assert m.mfa_status_change({"enabled":True,"recovery_codes_remaining":3},{"enabled":True,"recovery_codes_remaining":2})["recovery_count_delta"]==-1

def test_mfa_readiness_router():
    a=FastAPI();a.include_router(m.mfa_readiness_router(auth(False)));r=TestClient(a).get("/auth/mfa/readiness");assert r.json()["recovery_status"]=="not_enrolled" and r.headers["cache-control"]=="no-store"
