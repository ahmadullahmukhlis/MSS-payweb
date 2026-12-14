from fastapi import FastAPI,Header
from fastapi.testclient import TestClient
from sqlalchemy.orm import Mapped,mapped_column
from pyweb import Database,Model
from pyweb.nova_resources import Resource,AdminResources
from pyweb.nova_filter_api import filter_router
class Row(Model):
    __tablename__="nova_filter_api_test"
    id:Mapped[int]=mapped_column(primary_key=True)
    owner:Mapped[int]
    name:Mapped[str]
def test_filters_remain_scoped(tmp_path):
    db=Database("sqlite:///"+str(tmp_path/"items.db"));Row.__table__.create(db.engine)
    registry=AdminResources(db,{"rows":Resource(Row,("name",),lambda u:Row.owner==u,lambda u,a:u==1)})
    app=FastAPI()
    def user(x_user:int=Header(0)):return x_user
    app.include_router(filter_router(registry,user,catalog={"rows":{"name":str}}))
    try:
        with db.transaction() as s:s.add_all([Row(id=1,owner=1,name="x"),Row(id=2,owner=2,name="x")])
        with TestClient(app) as c:
            path="/admin/filters/rows";h={"x-user":"1"}
            assert c.post(path,json={"filters":{}}).status_code==404
            assert c.post(path,headers=h,json={"filters":{"owner":2}}).status_code==422
            assert c.post(path,headers=h,json={"filters":{"name":"x"}}).json()["data"]==[{"id":1,"fields":{"name":"x"}}]
    finally:db.engine.dispose()
