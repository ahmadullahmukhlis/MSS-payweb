from fastapi import FastAPI,Header
from fastapi.testclient import TestClient
from sqlalchemy.orm import Mapped,mapped_column
from pydantic import BaseModel
from pyweb import Database,Model
from pyweb.nova_resources import AdminResources,Resource
from pyweb.nova_actions import RecordActions,Action
from pyweb.nova_bulk_api import bulk_router
class Row(Model):
    __tablename__="nova_bulk_api_test"
    id:Mapped[int]=mapped_column(primary_key=True)
    owner:Mapped[int]
    value:Mapped[int]
class Change(BaseModel):
    value:int
def test_bulk_endpoint_rolls_back_on_denied_record(tmp_path):
    db=Database("sqlite:///"+str(tmp_path/"bulk.db"));Row.__table__.create(db.engine)
    resources=AdminResources(db,{"rows":Resource(Row,("value",),lambda u:Row.owner==u,lambda u,a:True)})
    actions=RecordActions(resources,{("rows","set"):Action(Change,lambda s,r,d:setattr(r,"value",d.value),lambda u,r:True)})
    app=FastAPI()
    def current(x_user:int=Header(0)):return x_user if x_user else None
    app.include_router(bulk_router(actions,current))
    try:
        with db.transaction() as s:s.add_all([Row(id=1,owner=1,value=0),Row(id=2,owner=2,value=0)])
        with TestClient(app) as c:
            path="/admin/bulk-actions/rows/set";h={"x-user":"1"}
            assert c.post(path,json={"identities":[1],"data":{"value":9}}).status_code==403
            assert c.post(path,headers=h,json={"identities":[1,2],"data":{"value":9}}).status_code==404
            with db.transaction() as s:assert s.get(Row,1).value==0
            assert c.post(path,headers=h,json={"identities":[1,1],"data":{"value":9}}).status_code==422
            assert c.post(path,headers=h,json={"identities":[1],"data":{"value":9}}).json()=={"completed":1}
            with db.transaction() as s:assert s.get(Row,1).value==9
    finally:db.engine.dispose()
