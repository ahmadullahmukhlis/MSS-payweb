import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pyweb.scout import MeiliEngine
from pyweb.scout_management_api import management_router

class Engine(MeiliEngine):
    def __init__(self):
        self.index="products"
        self.fields={"id","name"}
        self.calls=[]
    def _call(self,method,path,**kwargs):
        self.calls.append((method,path,kwargs))
        if path.startswith("/tasks/"):
            uid=int(path.rsplit("/",1)[1])
            return {"uid":uid,"indexUid":"products" if uid!=9 else "other","status":"succeeded"}
        return {"taskUid":4}

def client(e,authorize=lambda *a:True,required=True):
    app=FastAPI()
    app.include_router(management_router(e,lambda:1,authorize,require_confirmation=required))
    return TestClient(app)

PATH="/search/admin/delete-documents"

def test_confirmation_required_and_bound_to_selection():
    e=Engine()
    with client(e) as c:
        ids={"identities":["a","b"]}
        assert c.post(PATH,json=ids).status_code==409
        preview=c.post(PATH+"/preview",json=ids).json()
        assert c.post(PATH+"/confirmed",json={"identities":["a"],"digest":preview["digest"]}).status_code==422
        assert e.calls==[]
        r=c.post(PATH+"/confirmed",json={**ids,"digest":preview["digest"]})
        assert r.status_code==202
        assert r.json()=={"task":4}
        assert r.headers["cache-control"]=="private, no-store"
    assert e.calls[0][2]["json"]==["a","b"]

def test_legacy_deletion_remains_available():
    e=Engine()
    with client(e,required=False) as c:
        assert c.post(PATH,json={"identities":["a"]}).status_code==202

def test_task_inventory_order_and_scope():
    e=Engine()
    with client(e) as c:
        path="/search/admin/tasks"
        assert c.get(path,params=[("uids",2),("uids",1)]).json()=={
            "tasks":[{"task":2,"status":"succeeded"},{"task":1,"status":"succeeded"}]}
        assert c.get(path,params={"uids":9}).status_code==403
        assert c.get(path,params=[("uids",1),("uids",1)]).status_code==422

def test_task_authorization_before_provider():
    e=Engine()
    with client(e,lambda u,a,i,k:k==1) as c:
        assert c.get("/search/admin/tasks",params=[("uids",1),("uids",2)]).status_code==403
    assert not e.calls
