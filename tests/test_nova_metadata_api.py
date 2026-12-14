from fastapi import FastAPI,Header
from fastapi.testclient import TestClient
from sqlalchemy.orm import Mapped,mapped_column
from pydantic import BaseModel
from pyweb import Database,Model
from pyweb.nova_resources import Resource,AdminResources
from pyweb.nova_actions import RecordActions,Action
from pyweb.nova_metadata_api import metadata_router
class Row(Model):
    __tablename__="nova_metadata_api_test"
    id:Mapped[int]=mapped_column(primary_key=True)
    owner:Mapped[int]
class Empty(BaseModel):pass
def test_metadata_only_includes_allowed_records(tmp_path):
    db=Database("sqlite:///"+str(tmp_path/"nova.db"));Row.__table__.create(db.engine)
    registry=AdminResources(db,{"rows":Resource(Row,("owner",),lambda u:Row.owner==u,lambda u,a:u==1)})
    actions=RecordActions(registry,{("rows","edit"):Action(Empty,lambda *a:None,lambda u,r:True)})
    app=FastAPI()
    def current(x_user:int=Header(0)):return x_user
    app.include_router(metadata_router(actions,current))
    try:
        with db.transaction() as s:s.add_all([Row(id=1,owner=1),Row(id=2,owner=2)])
        with TestClient(app) as c:
            assert c.get("/admin/metadata/counts?names=rows").status_code==404
            h={"x-user":"1"}
            assert c.get("/admin/metadata/counts?names=rows",headers=h).json()=={"rows":1}
            assert c.get("/admin/metadata/rows/1/actions",headers=h).json()=={"id":1,"actions":["edit"]}
            assert c.get("/admin/metadata/rows/2/actions",headers=h).status_code==404
    finally:db.engine.dispose()
