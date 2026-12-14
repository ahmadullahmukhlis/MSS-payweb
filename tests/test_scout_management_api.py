from fastapi import FastAPI,Header
from fastapi.testclient import TestClient
from pyweb.scout import MeiliEngine
from pyweb.scout_management_api import management_router
class Engine(MeiliEngine):
    def __init__(self):self.index="items";self.fields={"id","name"};self.calls=[]
    def _call(self,method,path,**kw):
        self.calls.append((method,path,kw));return {"taskUid":42}
def test_management_rejects_unauthorized_batch_before_provider():
    e=Engine();app=FastAPI()
    def user(x_user:int=Header(0)):return x_user
    app.include_router(management_router(e,user,lambda u,a,i,v:u==1 and v!="private"))
    with TestClient(app) as c:
        h={"x-user":"1"}
        assert c.post("/search/admin/delete-documents",headers=h,json={"identities":["one","private"]}).status_code==403
        assert not e.calls
        assert c.patch("/search/admin/settings",headers=h,json={"searchable":["secret"]}).status_code==422
        assert c.patch("/search/admin/settings",headers=h,json={"searchable":["name"]}).json()=={"task":42}
        assert c.post("/search/admin/delete-documents",headers=h,json={"identities":["one"]}).status_code==202
        assert len(e.calls)==2
