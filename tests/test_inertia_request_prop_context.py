from fastapi import FastAPI,Request
from fastapi.testclient import TestClient
from pyweb.inertia_request_prop_context import ContextInertia
def test_context():
    app=FastAPI()
    pages=ContextInertia()
    @app.get("/")
    def index(request:Request):return pages.render_for(request,"Home",principal={"id":1,"secret":"x"},project=lambda u:{"id":u["id"]})
    assert TestClient(app).get("/",headers={"X-Inertia":"true"}).json()["props"]["auth"]=={"user":{"id":1}}
