import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pyweb.scout import MeiliEngine
from pyweb.scout_management_api import management_router
from pyweb.scout_delete_batch import deletion_digest

class Engine(MeiliEngine):
    def __init__(self):
        self.index="products"
        self.fields=frozenset({"id","title"})
        self.calls=[]
    def _call(self,method,path,**kwargs):
        self.calls.append((method,path))
        if path.endswith("/stats"):
            return {"numberOfDocuments":2,"isIndexing":False,"fieldDistribution":{"title":2,"hidden":2}}
        if path=="/tasks/1":return {"uid":1,"indexUid":"products","status":"succeeded"}
        if path=="/tasks/2":return {"uid":2,"indexUid":"other","status":"processing"}
        return {"taskUid":3}

def client(engine,authorize,user=1):
    app=FastAPI()
    app.include_router(management_router(engine,lambda:user,authorize))
    return TestClient(app)

def test_health_only_configured_fields():
    e=Engine()
    with client(e,lambda *a:True) as c:
        r=c.get("/search/admin/health")
        assert r.status_code==200
        assert r.headers["cache-control"]=="private, no-store"
        assert r.json()=={"index":"products","documents":2,"indexing":False,"fields":{"title":2}}

def test_task_status_and_foreign_task_denied():
    e=Engine()
    with client(e,lambda *a:True) as c:
        assert c.get("/search/admin/tasks/1").json()=={"task":1,"status":"succeeded"}
        assert c.get("/search/admin/tasks/2").status_code==403
        assert c.get("/search/admin/tasks/-1").status_code==422

def test_preview_no_provider_mutation():
    e=Engine()
    with client(e,lambda *a:True) as c:
        r=c.post("/search/admin/delete-documents/preview",json={"identities":["a","b"]})
        assert r.json()=={"index":"products","count":2,"digest":deletion_digest(e,["a","b"])}
        assert c.post("/search/admin/delete-documents/preview",json={"identities":["a","a"]}).status_code==422
    assert e.calls==[]

def test_denials_precede_provider():
    e=Engine()
    with client(e,lambda u,a,i,k:a=="delete" and k=="a") as c:
        assert c.get("/search/admin/health").status_code==403
        assert c.get("/search/admin/tasks/1").status_code==403
        assert c.post("/search/admin/delete-documents/preview",json={"identities":["a","b"]}).status_code==403
    assert e.calls==[]
