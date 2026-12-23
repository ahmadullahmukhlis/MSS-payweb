import asyncio
import pytest
from fastapi import FastAPI, Depends
from fastapi.testclient import TestClient
from pyweb.authorization_named_action_registry import ActionPolicy, NamedActions


async def allow(user, *args):
    return True


async def deny(user, *args):
    return False


def registry():
    return NamedActions({"read": ActionPolicy((allow,)), "write": ActionPolicy((deny,)),
                         "blocked": ActionPolicy((allow,), (allow,))})


def test_async_allow():
    assert asyncio.run(registry().permits_async("read", 1)) is True


def test_async_deny_overrides():
    assert asyncio.run(registry().permits_async("blocked", 1)) is False


def test_async_anonymous_unknown():
    r = registry()
    assert not asyncio.run(r.permits_async("read", None))
    assert not asyncio.run(r.permits_async("unknown", 1))


def test_async_mixed_any_policy():
    r = NamedActions({"a": ActionPolicy((deny, lambda *_: True), mode="any")})
    assert asyncio.run(r.permits_async("a", 1))


def test_strict_boolean():
    r = NamedActions({"a": ActionPolicy((lambda *_: 1,)), "b": ActionPolicy((allow,), (lambda *_: None,))})
    assert not asyncio.run(r.permits_async("a", 1))
    assert not asyncio.run(r.permits_async("b", 1))


def test_require_all_and_any():
    r = registry()
    assert asyncio.run(r.require_all_async(["read"], 1)) == ("read",)
    assert asyncio.run(r.require_any_async(["write", "read"], 1)) == "read"
    with pytest.raises(PermissionError):
        asyncio.run(r.require_all_async(["read", "write"], 1))


def test_reports():
    r = registry()
    assert asyncio.run(r.permitted_actions_async(1)) == ("read",)
    assert asyncio.run(r.denied_actions_async(1)) == ("write", "blocked")
    assert asyncio.run(r.decision_report_async(["read", "write"], 1)) == {"read": True, "write": False}


def test_invalid_names_before_callbacks():
    r = registry()
    for names in (["read", "read"], [[]], [], [""]):
        with pytest.raises(ValueError):
            asyncio.run(r.require_all_async(names, 1))


def test_guard_does_not_execute_denied_handler():
    seen = []
    r = registry()
    with pytest.raises(PermissionError):
        asyncio.run(r.guard_async("write", lambda user: seen.append(user))(1))
    assert not seen
    assert asyncio.run(r.guard_async("read", lambda user: user + 1)(1)) == 2


def test_fastapi_dependency():
    app = FastAPI()
    r = registry()
    @app.get("/read")
    async def read(user=Depends(r.dependency_async("read", lambda: 1))):
        return {"id": user}
    @app.get("/write")
    async def write(user=Depends(r.dependency_async("write", lambda: 1))):
        return {"id": user}
    client = TestClient(app)
    assert client.get("/read").json() == {"id": 1}
    response = client.get("/write")
    assert response.status_code == 403
    assert response.headers["Cache-Control"] == "no-store"
