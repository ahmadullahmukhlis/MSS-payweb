import pytest
from fastapi import Depends, FastAPI, HTTPException
from fastapi.testclient import TestClient
from pyweb.core import Router


class Controller:
    def index(self): return []
    def create(self): return {"form": "create"}
    def store(self): return {"created": True}
    def show(self, id: str): return {"id": id}
    def edit(self, id: str): return {"edit": id}
    def update(self, id: str): return {"updated": id}
    def destroy(self, id: str): return {"deleted": id}


def test_browser_resource_routes_and_names():
    router = Router(prefix="/v1")
    router.resource("/items", Controller(), browser=True)
    app = FastAPI()
    app.include_router(router)
    with TestClient(app) as client:
        assert client.get("/v1/items/create").json() == {"form": "create"}
        assert client.get("/v1/items/abc").json() == {"id": "abc"}
        assert client.get("/v1/items/abc/edit").json() == {"edit": "abc"}
        assert client.post("/v1/items").json() == {"created": True}
    assert str(app.url_path_for("items.edit", id="abc")) == "/v1/items/abc/edit"
    assert len(router.routes) == 7


def test_create_precedes_dynamic_show():
    router = Router()
    router.resource("/items", Controller(), only=["show", "create"])
    app = FastAPI()
    app.include_router(router)
    assert TestClient(app).get("/items/create").json() == {"form": "create"}


def test_api_resource_excludes_forms():
    router = Router()
    router.api_resource("/items", Controller())
    assert {r.name for r in router.routes} == {
        "items.index", "items.store", "items.show", "items.update", "items.destroy"
    }
    with pytest.raises(ValueError):
        router.api_resource("/other", Controller(), only=["create"])


def test_resource_dependencies_and_denial():
    calls = []
    def common(): calls.append("common")
    def deny():
        calls.append("deny")
        raise HTTPException(403)
    router = Router()
    router.resource("/items", Controller(), only=["index", "destroy"],
                    dependencies=[Depends(common)],
                    action_dependencies={"destroy": [Depends(deny)]})
    app = FastAPI()
    app.include_router(router)
    with TestClient(app) as client:
        assert client.get("/items").status_code == 200
        assert calls == ["common"]
        assert client.delete("/items/1").status_code == 403
        assert calls == ["common", "common", "deny"]


def test_resource_collision_rejects_entire_batch():
    router = Router(prefix="/v1")
    router.get("/items/{key}", lambda key: key, name="existing")
    before = list(router.routes)
    with pytest.raises(ValueError):
        router.resource("/items", Controller(), browser=True)
    assert router.routes == before


def test_resource_name_collision_and_invalid_dependencies():
    router = Router()
    router.get("/elsewhere", lambda: [], name="items.show")
    before = list(router.routes)
    with pytest.raises(ValueError):
        router.resource("/items", Controller(), only=["index", "show"])
    with pytest.raises(ValueError):
        router.resource("/items", Controller(), only=["index"], action_dependencies={"show": []})
    with pytest.raises(ValueError):
        router.resource("/items", Controller(), only=["index"], dependencies=[object()])
    assert router.routes == before


def test_resource_registration_rolls_back_on_framework_error(monkeypatch):
    router = Router()
    original = router.add_api_route
    def fail_second(path, handler, **options):
        if options["name"] == "items.show":
            raise RuntimeError("route construction failed")
        return original(path, handler, **options)
    monkeypatch.setattr(router, "add_api_route", fail_second)
    with pytest.raises(RuntimeError):
        router.resource("/items", Controller(), only=["index", "show"])
    assert not router.routes
