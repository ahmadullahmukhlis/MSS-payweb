import pytest
from fastapi import FastAPI, APIRouter, Depends, HTTPException
from fastapi.testclient import TestClient
from pyweb.route_group import RouteGroup


def test_prefix():
    group = RouteGroup()
    assert group.prefix("/api").path_prefix == "/api"
    assert group.path_prefix == ""


def test_named():
    assert RouteGroup().named("api").named("users").name_prefix == "api.users"


def test_with_dependencies():
    assert len(RouteGroup().with_dependencies(Depends(lambda: None)).dependencies) == 1


def test_tagged():
    assert RouteGroup().tagged("api", "api").tags == ("api",)


def test_group():
    assert RouteGroup().group(prefix="/v1", name="v1").route_name("index") == "v1.index"


def test_path():
    assert RouteGroup("/api").path("/users/{id}") == "/api/users/{id}"
    with pytest.raises(ValueError):
        RouteGroup().path("/../private")


def test_route_name():
    assert RouteGroup(name_prefix="api").route_name("show") == "api.show"


def test_add():
    def denied():
        raise HTTPException(403)
    app = FastAPI()
    router = APIRouter()
    group = RouteGroup("/api").with_dependencies(Depends(denied))
    group.add(router, "GET", "/items", lambda: [], name="index")
    app.include_router(router)
    assert TestClient(app).get("/api/items").status_code == 403


def test_url_for():
    router = APIRouter()
    group = RouteGroup("/api", "api")
    group.add(router, "GET", "/items/{id}", lambda id: id, name="show")
    assert str(group.url_for(router, "show", id="1")) == "/api/items/1"


def test_describe():
    assert RouteGroup("/api").tagged("api").describe() == {
        "prefix": "/api", "name_prefix": "", "tags": ("api",), "dependency_count": 0}
