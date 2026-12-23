import pytest
from pyweb.core import Router
from fastapi.testclient import TestClient
from fastapi import FastAPI

@pytest.fixture
def router():
    router = Router()
    @router.get("/items/{id}", name="show", tags=["api"], deprecated=True)
    def show(id: int):
        return {"id": id}
    @router.get("/private", name="private", include_in_schema=False)
    def private():
        return {}
    return router


def test_schema_routes(router):
    assert len(router.schema_routes()) == 1

def test_hidden_routes(router):
    assert len(router.hidden_routes()) == 1

def test_deprecated_routes(router):
    assert len(router.deprecated_routes()) == 1

def test_routes_with_tag(router):
    assert len(router.routes_with_tag("api")) == 1

def test_route_parameter_names(router):
    assert router.route_parameter_names("show") == ("id",)

def test_require_unique_routes(router):
    assert router.require_unique_routes() is router

def test_route_path_matches(router):
    assert router.route_path_matches("/items/12") == ("show",)

def test_html_response(router):
    assert router.html_response("/about", "<p>About</p>", name="about").has_route("/about")

def test_permanent_redirect(router):
    assert router.permanent_redirect("/old", "/new", name="old").has_route("/old")

def test_head_no_content(router):
    assert router.head_no_content("/health", name="health").has_route("/health", "HEAD")

def test_real_responses(router):
    router.html_response("/about", "<p>About</p>")
    router.permanent_redirect("/old", "/about")
    router.head_no_content("/health")
    app = FastAPI()
    app.include_router(router)
    with TestClient(app) as client:
        assert client.get("/about").text == "<p>About</p>"
        assert client.get("/old", follow_redirects=False).status_code == 308
        assert client.head("/health").status_code == 204

def test_duplicate_routes(router):
    router.get("/items/{id}", lambda: None, name="show")
    with pytest.raises(ValueError):
        router.require_unique_routes()
