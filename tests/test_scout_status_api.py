from fastapi import FastAPI,Header
from fastapi.testclient import TestClient
from pyweb.scout import MeiliEngine
from pyweb.scout_status_api import status_router
class Engine(MeiliEngine):
    def __init__(self):self.index="orders";self.fields={"id"};self.calls=[]
    def _call(self,method,path):
        self.calls.append(path)
        if path.endswith("/stats"):return {"numberOfDocuments":1,"isIndexing":False,"fieldDistribution":{"id":1}}
        return {"indexUid":"foreign" if path.endswith("/2") else "orders","status":"succeeded"}
def test_status_policy_precedes_provider_calls():
    e=Engine();app=FastAPI()
    def current(x_user:int=Header(0)):return x_user
    app.include_router(status_router(e,current,lambda u,a,i,t:u==1))
    with TestClient(app) as c:
        assert c.get("/search/admin/health").status_code==403 and not e.calls
        h={"x-user":"1"}
        assert c.get("/search/admin/health",headers=h).json()["documents"]==1
        assert c.get("/search/admin/tasks/1",headers=h).json()=={"task":1,"status":"succeeded"}
        assert c.get("/search/admin/tasks/2",headers=h).status_code==403
        assert c.get("/search/admin/tasks/-1",headers=h).status_code==422
