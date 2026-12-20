import pytest
from pyweb import security_permissions_policy_middleware as m
import asyncio

def test_validate_features():
    with pytest.raises(ValueError):m.validate_features(["bad;"])

def test_disabled_policy():
    assert m.disabled_policy(["camera","microphone"])==b"camera=(), microphone=()"

def test_parse_disabled_policy():
    assert m.parse_disabled_policy(b"camera=()")==("camera",)

def test_merge_disabled():
    assert m.merge_disabled(["camera"],["camera","geolocation"])==b"camera=(), geolocation=()"

def test_apply_policy():
    assert m.apply_policy([(b"Permissions-Policy",b"old")],["camera"])==[(b"permissions-policy",b"camera=()")]

def test_policy_features():
    with pytest.raises(ValueError):m.policy_features([])

def test_missing_features():
    assert m.missing_features([(b"permissions-policy",b"camera=()")],["camera","microphone"])==("microphone",)

def test_require_disabled():
    with pytest.raises(AssertionError):m.require_disabled([(b"permissions-policy",b"camera=()")],["microphone"])

def test_policy_report():
    assert m.policy_report([(b"permissions-policy",b"camera=()")],["camera"])["satisfied"]

def test_StrictPermissionsPolicy():
    seen=[]
    async def app(scope,receive,send):await send({"type":"http.response.start","headers":[]})
    async def send(message):seen.append(message)
    asyncio.run(m.StrictPermissionsPolicy(app,disabled=["camera"])({"type":"http"},None,send))
    assert m.policy_features(seen[0]["headers"])==("camera",)
