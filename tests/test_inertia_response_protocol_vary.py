from fastapi import FastAPI,Request
from fastapi.testclient import TestClient
from pyweb.inertia import Inertia
from pyweb.inertia_response_protocol_vary import InertiaVary
def test_vary():
    app=FastAPI()
    app.add_middleware(InertiaVary)
    @app.get("/")
    def index(request:Request):return Inertia().render(request,"Home")
    assert "x-inertia-partial-data" in TestClient(app).get("/").headers["vary"]
