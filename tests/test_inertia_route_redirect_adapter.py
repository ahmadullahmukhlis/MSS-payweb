from fastapi import FastAPI,Request
from fastapi.testclient import TestClient
from pyweb.inertia import Inertia
from pyweb.inertia_route_redirect_adapter import redirect_named
def test_redirect():
    app=FastAPI()
    @app.get("/items/{id}",name="item")
    def item(id:int):return {"id":id}
    @app.post("/save")
    def save(request:Request):return redirect_named(Inertia(),request,"item",id=5)
    r=TestClient(app).post("/save",follow_redirects=False)
    assert r.status_code==303 and r.headers["location"]=="/items/5"
