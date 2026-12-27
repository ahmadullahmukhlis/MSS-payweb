import asyncio
import pytest
from pyweb.middleware_registry import MiddlewareRegistry


def registry():
    r = MiddlewareRegistry()
    for name in ("auth", "log", "session"):
        def factory(app, name=name):
            async def wrapped(scope, receive, send):
                scope["trace"].append(name)
                await app(scope, receive, send)
            return wrapped
        r.register(name, factory)
    return r.group("web", ["auth", "log", "session"]).group("logging", ["log"])


def test_group_exclusion():
    assert registry().plan(["web"], exclude=["logging"]) == ("auth", "session")


def test_stable_priority():
    assert registry().plan(["web"], priority=["session", "auth"]) == ("session", "log", "auth")


def test_unique_plan():
    assert registry().plan(["web", "auth"], unique=True) == ("auth", "log", "session")


def test_invalid_priority():
    with pytest.raises(ValueError):
        registry().plan(["web"], priority=["web"])


def test_compose_route_plan():
    async def app(scope, receive, send):
        scope["trace"].append("app")
    scope = {"trace": []}
    wrapped = registry().compose_plan(app, ["web"], exclude=["log"], priority=["session", "auth"])
    asyncio.run(wrapped(scope, None, None))
    assert scope["trace"] == ["session", "auth", "app"]
