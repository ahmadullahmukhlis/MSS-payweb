from fastapi import FastAPI,Request
from fastapi.testclient import TestClient
from pyweb.inertia import Inertia,lazy
from pyweb.inertia_partial_request_test_helper import partial_headers
def test_partial():
    app=FastAPI()
    @app.get("/")
    def index(request:Request):return Inertia().render(request,"Home",{"a":1,"b":lazy(lambda:2)})
    response=TestClient(app).get("/",headers=partial_headers("Home",only=["a"]))
    assert response.json()["props"]=={"a":1}
