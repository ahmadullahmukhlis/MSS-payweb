import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy.orm import Mapped,mapped_column
from pyweb import Database,Model
from pyweb.scout_collection_engine import CollectionEngine
from pyweb.scout_search_api import search_router

class Item(Model):
    __tablename__="scout_search_continuation_test"
    id:Mapped[int]=mapped_column(primary_key=True)
    owner:Mapped[int]

class Engine(CollectionEngine):
    def __init__(self):self.calls=[]
    def search(self,term,*,limit,offset,fields):
        self.calls.append(offset)
        return [{"id":str(i)} for i in [1,2,3][offset:offset+limit]]

@pytest.fixture
def db():
    db=Database("sqlite://")
    Item.__table__.create(db.engine)
    with db.transaction() as s:
        s.add_all([Item(id=1,owner=2),Item(id=2,owner=2),Item(id=3,owner=1)])
    yield db
    db.engine.dispose()

def client(db,engine,*,enabled,authorize=lambda u:True):
    app=FastAPI()
    app.include_router(search_router(db,engine,Item,lambda:1,scope=lambda u:Item.owner==u,
                                    project=lambda r:r.id,authorize=authorize,continuation=enabled))
    return TestClient(app)

def test_continuation_over_private_page(db):
    engine=Engine()
    with client(db,engine,enabled=True) as c:
        first=c.get("/search",params={"q":"test","limit":2})
        assert first.status_code==200
        assert first.headers["cache-control"]=="private, no-store"
        assert first.json()=={"items":[],"limit":2,"offset":0,"returned":0,"next_offset":2}
        second=c.get("/search",params={"q":"test","limit":2,"offset":2})
        assert second.json()=={"items":[3],"limit":2,"offset":2,"returned":1,"next_offset":None}

def test_default_response_unchanged(db):
    with client(db,Engine(),enabled=False) as c:
        assert c.get("/search",params={"q":"test","limit":2}).json()=={"items":[],"limit":2,"offset":0}

def test_denial_before_search(db):
    engine=Engine()
    with client(db,engine,enabled=True,authorize=lambda u:False) as c:
        assert c.get("/search",params={"q":"test"}).status_code==403
    assert not engine.calls
