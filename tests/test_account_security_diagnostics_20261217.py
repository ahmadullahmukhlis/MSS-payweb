import pytest
from pyweb import auth_account_security_summary as m
from types import SimpleNamespace
from contextlib import nullcontext
def auth(state,providers):
    return SimpleNamespace(db=SimpleNamespace(transaction=lambda:nullcontext(SimpleNamespace(get=lambda *a:state,scalars=lambda q:iter(providers)))))
def policy(actor,uid):return actor==uid
def summary():return {"email_verified":True,"mfa_enabled":False,"social_providers":["github"]}

def test_validate_identity():
    with pytest.raises(ValueError):m.validate_identity(0)

def test_state_flags():
    assert m.state_flags(None)=={"email_verified":False,"mfa_enabled":False}

def test_provider_names():
    assert m.provider_names(["github","github"])==["github"]

def test_inspect_security():
    assert m.inspect_security(auth(SimpleNamespace(verified=1,mfa_secret=None),["github"]),1,actor=1,authorize=policy)==summary()

def test_missing_requirements():
    assert m.missing_requirements(summary())==("mfa_enabled",)

def test_require_security():
    with pytest.raises(PermissionError):m.require_security(summary())

def test_provider_linked():
    assert m.provider_linked(summary(),"github")

def test_security_changes():
    assert m.security_changes(summary(),{**summary(),"social_providers":[]})["unlinked"]==("github",)

def test_policy_report():
    assert not m.policy_report(summary())["satisfied"]

def test_authorized_policy_report():
    assert m.authorized_policy_report(auth(None,[]),1,actor=1,authorize=policy)["missing"]==("email_verified","mfa_enabled")
