import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pyweb.core import Router

class Controller:
    def index(self):return ["item"]
    def show(self,id:int):return {"id":id}

def test_resource_exclusions():
    router=Router()
    router.resource("/items",Controller(),except_actions=["store","update","destroy"])
    app=FastAPI();app.include_router(router)
    with TestClient(app) as c:
        assert c.get("/items").json()==["item"]
        assert c.get("/items/4").json()=={"id":4}
        assert c.post("/items").status_code==405
    assert {route.name for route in router.routes}=={"items.index","items.show"}
    with pytest.raises(ValueError):Router().resource("/items",Controller(),only=["index"],except_actions=["show"])
    with pytest.raises(ValueError):Router().resource("/items",Controller(),except_actions=["unknown"])
