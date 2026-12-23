import pytest
from fastapi import FastAPI, Request
from fastapi.testclient import TestClient
from pyweb.http_route_method_override import RouteMethodOverride, override_routes


def client(authorize=lambda *_: True, **options):
    app = FastAPI()
    @app.api_route("/{path:path}", methods=["POST", "GET", "PATCH", "DELETE", "PUT"])
    async def endpoint(request: Request):
        return {"method": request.method, "override": request.headers.get("x-http-method-override")}
    app.add_middleware(RouteMethodOverride, routes={"/items": ["PATCH", "DELETE"]},
                       authorize=authorize, **options)
    return TestClient(app)


def test_async_permission_and_effective_method():
    async def allow(scope, method):
        return scope["method"] == "POST" and method == "PATCH"
    response = client(allow).post("/items", headers={"X-HTTP-Method-Override": "PATCH"})
    assert response.json() == {"method": "PATCH", "override": None}


def test_async_permission_denied():
    async def deny(*args):
        return False
    response = client(deny).post("/items", headers={"X-HTTP-Method-Override": "DELETE"})
    assert response.status_code == 403
    assert response.headers["cache-control"] == "no-store"


def test_no_override():
    assert client().post("/items").json()["method"] == "POST"


def test_other_route_denied():
    assert client().post("/other", headers={"X-HTTP-Method-Override": "PATCH"}).status_code == 403


def test_unlisted_method_denied():
    assert client().post("/items", headers={"X-HTTP-Method-Override": "PUT"}).status_code == 403


def test_invalid_method():
    assert client().post("/items", headers={"X-HTTP-Method-Override": "GET"}).status_code == 400


def test_duplicate_headers():
    headers = [("X-HTTP-Method-Override", "PATCH"), ("X-HTTP-Method-Override", "DELETE")]
    assert client().post("/items", headers=headers).status_code == 400


def test_non_post_policy():
    headers = {"X-HTTP-Method-Override": "PATCH"}
    assert client().get("/items", headers=headers).status_code == 400
    assert client(reject_non_post=False).get("/items", headers=headers).json() == {
        "method": "GET", "override": None}


def test_truthy_nonboolean_denied():
    assert client(lambda *_: 1).post("/items", headers={"X-HTTP-Method-Override": "PATCH"}).status_code == 403


def test_route_validation():
    for path in ("//other", "/a/../b", "/a?b", "/a%2Fb", "/a b"):
        with pytest.raises(ValueError):
            override_routes({path: ["PATCH"]})
