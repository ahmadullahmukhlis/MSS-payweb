import pytest
from fastapi import FastAPI,Request
from fastapi.testclient import TestClient
from pyweb.inertia import Inertia
from pyweb.inertia_shared_prop_pipeline import SharedProps
def test_shared():
    inertia=Inertia(shared=SharedProps([lambda r:{"locale":r.headers.get("X-Locale")},lambda r:{"app":"demo"}]))
    app=FastAPI()
    @app.get("/")
    def index(request:Request):return inertia.render(request,"Home")
    c=TestClient(app)
    assert c.get("/",headers={"X-Inertia":"true","X-Locale":"ps"}).json()["props"]=={"locale":"ps","app":"demo"}
    assert c.get("/",headers={"X-Inertia":"true"}).json()["props"]["locale"] is None
    with pytest.raises(ValueError):SharedProps([lambda r:{"a":1},lambda r:{"a":2}])(None)
