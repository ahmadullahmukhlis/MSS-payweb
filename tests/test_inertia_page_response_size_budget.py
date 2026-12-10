from fastapi import FastAPI,Request
from fastapi.testclient import TestClient
from pyweb.inertia_page_response_size_budget import BoundedInertia
def test_budget():
    app=FastAPI()
    inertia=BoundedInertia(max_bytes=1024)
    @app.get("/")
    def home(request:Request):return inertia.render(request,"Home",{"data":"x"*2000})
    response=TestClient(app).get("/",headers={"X-Inertia":"true"})
    assert response.status_code==500 and response.headers["cache-control"]=="no-store"
