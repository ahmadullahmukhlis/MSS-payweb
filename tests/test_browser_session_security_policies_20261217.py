import pytest
from pyweb import auth_browser_session_security_summary as m
import asyncio
from types import SimpleNamespace
from contextlib import nullcontext
from fastapi import HTTPException,Response
def auth():
    def get(model,uid):
        return object() if model is m.User else SimpleNamespace(verified=1,mfa_secret=None)
    return SimpleNamespace(db=SimpleNamespace(transaction=lambda:nullcontext(SimpleNamespace(get=get))),sessions=SimpleNamespace(current=lambda:1))
def status():return {"email_verified":True,"mfa_enabled":False}

def test_security_flags():
    assert m.security_flags(None)=={"email_verified":False,"mfa_enabled":False}

def test_read_session_security():
    assert m.read_session_security(auth(),1)==status()

def test_validate_policy():
    with pytest.raises(ValueError):m.validate_policy(1,False)

def test_missing_security():
    assert m.missing_security(status(),mfa=True)==("mfa_enabled",)

def test_require_security():
    with pytest.raises(HTTPException) as e:m.require_security(status(),mfa=True)
    assert e.value.status_code==403

def test_security_report():
    assert m.security_report(status())["satisfied"]

def test_session_security_dependency():
    assert m.session_security_dependency(auth())(1)==1

def test_verified_session_dependency():
    assert m.verified_session_dependency(auth())(1)==1

def test_mfa_session_dependency():
    with pytest.raises(HTTPException):m.mfa_session_dependency(auth())(1)

def test_policy_status_router():
    assert m.policy_status_router(auth()).routes[0].path=="/auth/session/security/policy"
