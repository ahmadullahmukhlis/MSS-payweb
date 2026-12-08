import pytest
from fastapi import Request
from fastapi.testclient import TestClient
from pyweb.core import Application
from pyweb.inertia_component_registry_provider import Pages,PagesProvider
def test_registry():
    app=Application(providers=[PagesProvider(["Home"])])
    pages=app.container.resolve(Pages)
    @app.get("/")
    def home(request:Request):return pages.render(request,"Home",{"id":1})
    assert TestClient(app).get("/",headers={"X-Inertia":"true"}).json()["component"]=="Home"
    with pytest.raises(ValueError):pages.render(None,"Unknown")
