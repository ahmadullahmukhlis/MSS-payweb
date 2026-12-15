import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pyweb.core import Router

class Controller:
    def show(self,slug:str):return {"slug":slug}

def test_custom_resource_parameter():
    router=Router()
    router.resource("/items",Controller(),only=["show"],parameter="slug")
    app=FastAPI();app.include_router(router)
    with TestClient(app) as client:
        assert client.get("/items/sample").json()=={"slug":"sample"}
    assert str(app.url_path_for("items.show",slug="sample"))=="/items/sample"
    with pytest.raises(ValueError):Router().resource("/items",Controller(),only=["show"],parameter="bad/name")
