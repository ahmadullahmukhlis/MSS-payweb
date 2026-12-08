from fastapi import FastAPI,Request
from fastapi.testclient import TestClient
from pyweb.inertia import Inertia
from pyweb.inertia_deferred_group_contract import deferred_group
def test_deferred():
    calls=[]
    app=FastAPI()
    @app.get("/")
    def home(request:Request):
        return Inertia().render(request,"Home",deferred_group("reports",{"total":lambda:(calls.append(1) or 42)}))
    c=TestClient(app)
    initial=c.get("/",headers={"X-Inertia":"true"}).json()
    assert initial["deferredProps"]=={"reports":["total"]} and calls==[]
    partial=c.get("/",headers={"X-Inertia":"true","X-Inertia-Partial-Component":"Home","X-Inertia-Partial-Data":"total"}).json()
    assert partial["props"]=={"total":42} and calls==[1]
