import pytest
from fastapi import FastAPI, Depends
from fastapi.testclient import TestClient
from pyweb.named_rate_limits import NamedRateLimits
from pyweb.services import RateLimiter


def registry():
    return NamedRateLimits().register("api", RateLimiter(1, 60), lambda request: "user")


def test_register():
    assert registry().has("api")
    with pytest.raises(ValueError):
        registry().register("api", RateLimiter(1, 60), lambda request: "user")


def test_register_if_missing():
    assert not registry().register_if_missing("api", RateLimiter(1, 60), lambda request: "user")


def test_has():
    assert not registry().has("other")


def test_names():
    assert registry().names() == ("api",)


def test_forget():
    reg = registry()
    assert reg.forget("api")
    assert not reg.has("api")


def test_catalog():
    assert registry().catalog() == ({"name": "api"},)


def test_key():
    reg = registry()
    assert reg.key("api", "user") != reg.key("api", "other")


def test_decision():
    reg = registry()
    first = reg.decision("api", "user")
    second = reg.decision("api", "user")
    assert first != second


def test_dependency():
    app = FastAPI()
    reg = registry()
    @app.get("/", dependencies=[Depends(reg.dependency("api"))])
    def endpoint():
        return {"ok": True}
    client = TestClient(app)
    assert client.get("/").status_code == 200
    assert client.get("/").status_code == 429


def test_dependencies():
    reg = registry()
    with pytest.raises(ValueError):
        reg.dependencies(["api", "api"])
    with pytest.raises(KeyError):
        reg.dependencies(["missing"])
    assert callable(reg.dependencies(["api"]))
