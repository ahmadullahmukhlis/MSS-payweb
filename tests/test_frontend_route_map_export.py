import pytest
from pyweb.core import Application,Router
from pyweb.frontend_route_map_export import frontend_routes
def test_routes():
    router=Router()
    @router.get("/items/{id}",name="items.show")
    def show(id:int):return {"id":id}
    app=Application(router)
    assert frontend_routes(app,names=["items.show"])=={"items.show":{"path":"/items/{id}","methods":["GET"]}}
    with pytest.raises(ValueError):frontend_routes(app,names=["unknown"])


def test_nested_frontend_routes_match_runtime_and_wayfinder():
    from fastapi import FastAPI,APIRouter
    from fastapi.testclient import TestClient
    from pyweb.frontend_route_map_export import route_url
    from pyweb.wayfinder import build_route
    child=APIRouter(prefix="/items")
    @child.get("/{id:int}",name="nested.show")
    def show(id:int):return {"id":id}
    parent=APIRouter(prefix="/v2")
    parent.include_router(child,prefix="/catalog")
    app=FastAPI()
    app.include_router(parent,prefix="/api")
    expected="/api/v2/catalog/items/{id}"
    assert frontend_routes(app,names=["nested.show"])=={
        "nested.show":{"path":expected,"methods":["GET"]}}
    assert frontend_routes(app,names=["nested.show"],methods=["POST"])=={
        "nested.show":{"path":expected,"methods":[]}}
    url=route_url(app,["nested.show"],"nested.show",{"id":"42"})
    assert build_route(app,"nested.show",{"id":42})=={"url":url,"method":"GET"}
    assert url==str(app.url_path_for("nested.show",id=42))
    with TestClient(app) as client:
        assert client.get(url).json()=={"id":42}

def test_nested_duplicate_names_rejected():
    from fastapi import FastAPI,APIRouter
    child=APIRouter()
    child.add_api_route("/item",lambda:{"ok":True},name="duplicate")
    app=FastAPI()
    app.include_router(child,prefix="/one")
    app.include_router(child,prefix="/two")
    with pytest.raises(ValueError,match="Ambiguous route name"):
        frontend_routes(app,names=["duplicate"])

def test_frontend_inventory_excludes_non_api_routes():
    from fastapi import FastAPI
    from starlette.responses import PlainTextResponse
    app=FastAPI()
    app.add_route("/plain",lambda request:PlainTextResponse("ok"),name="plain")
    with pytest.raises(ValueError,match="Missing named frontend route"):
        frontend_routes(app,names=["plain"])
