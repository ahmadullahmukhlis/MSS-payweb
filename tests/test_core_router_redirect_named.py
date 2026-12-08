from fastapi import Request
from fastapi.testclient import TestClient
from pyweb.core import Application
from pyweb.core_router_redirect_named import redirect_to
def test_redirect():
    app=Application()
    @app.get("/items/{id}",name="item")
    def item(id:int):return {"id":id}
    @app.post("/save")
    def save(request:Request):return redirect_to(request,"item",parameters={"id":3})
    r=TestClient(app).post("/save",follow_redirects=False)
    assert r.status_code==303 and r.headers["location"]=="/items/3"
