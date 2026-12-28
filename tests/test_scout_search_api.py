from fastapi import FastAPI,Header
from fastapi.testclient import TestClient
from sqlalchemy.orm import Mapped,mapped_column
from pyweb import Database,Model
from pyweb.scout import MeiliEngine
from pyweb.scout_search_api import search_router

class Record(Model):
    __tablename__="scout_search_api_test"
    id:Mapped[int]=mapped_column(primary_key=True)
    owner:Mapped[int]

class Engine(MeiliEngine):
    def __init__(self):self.calls=0
    def search(self,term,*,limit,offset,fields):
        assert fields==["id"]
        self.calls+=1;return [{"id":"2"},{"id":"1"}]

def test_search_hydrates_authorized_rows_only(tmp_path):
    db=Database("sqlite:///"+str(tmp_path/"s.db"))
    Record.__table__.create(db.engine)
    with db.transaction() as s:s.add_all([Record(id=1,owner=1),Record(id=2,owner=2)])
    engine=Engine();app=FastAPI()
    def user(x_user:int=Header(0)):return x_user
    app.include_router(search_router(db,engine,Record,user,scope=lambda u:Record.owner==u,
                                    project=lambda r:{"id":r.id},authorize=lambda u:u>0))
    try:
        with TestClient(app) as c:
            assert c.get("/search?q=test").status_code==403
            assert engine.calls==0
            r=c.get("/search?q=test",headers={"x-user":"1"})
            assert r.status_code==200,r.text
            assert r.json()["items"]==[{"id":1}]
            assert r.headers["cache-control"]=="private, no-store"
    finally:db.engine.dispose()
