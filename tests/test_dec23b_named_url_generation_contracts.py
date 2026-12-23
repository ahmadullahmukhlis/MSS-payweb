from pyweb.routing_named_url_cache import *
from fastapi import FastAPI
def registry():
    app=FastAPI()
    @app.get("/items/{id}",name="item")
    def item(id:int): return {"id":id}
    return NamedUrls(app)

def test_route_names():
    assert "item" in registry().route_names()

def test_has_route():
    assert registry().has_route("item")

def test_route_parameters():
    assert registry().route_parameters("item")==("id",)

def test_resolve_checked():
    assert registry().resolve_checked("item",{"id":2})=="/items/2"

def test_resolve_many():
    assert registry().resolve_many([("item",{"id":1}),("item",{"id":2})])==("/items/1","/items/2")

def test_path_query():
    assert registry().path_query("item",{"id":2},{"q":"a b"})=="/items/2?q=a+b"

def test_path_fragment():
    assert registry().path_fragment("item",{"id":1},"a b")=="/items/1#a%20b"

def test_absolute_path():
    assert registry().absolute_path("item",{"id":1},"https://example.com")== "https://example.com/items/1"

def test_warm():
    assert registry().warm([("item",{"id":1})])==("/items/1",)

def test_cache_report():
    assert registry().cache_report()["capacity"]==256
