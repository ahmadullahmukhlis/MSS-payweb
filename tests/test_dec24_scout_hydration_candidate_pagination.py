import pytest
from sqlalchemy.orm import Mapped,mapped_column
from pyweb import Database,Model
from pyweb.scout_collection_engine import CollectionEngine
from pyweb.scout_hydration import hydration_search_page,hydration_search_collect,hydration_collect,hydration_projection_order

class Item(Model):
    __tablename__="scout_candidate_pagination_test"
    id:Mapped[int]=mapped_column(primary_key=True)
    owner:Mapped[int]

class Engine(CollectionEngine):
    def __init__(self,ids):
        self.ids=ids
        self.calls=[]
    def search(self,term,*,limit,offset,fields):
        self.calls.append(offset)
        return [{"id":str(i)} for i in self.ids[offset:offset+limit]]

@pytest.fixture
def db():
    db=Database("sqlite://")
    Item.__table__.create(db.engine)
    with db.transaction() as s:
        s.add_all([Item(id=i,owner=1 if i>=3 else 2) for i in range(1,6)])
    yield db
    db.engine.dispose()

def options():
    return {"scope":lambda u:Item.owner==u,"project":lambda row:row.id}

def test_private_full_page_does_not_stop_search(db):
    e=Engine([1,2,3,4,5])
    result=hydration_search_collect(db,e,Item,1,"q",limit=2,**options())
    assert result=={"data":[3,4,5],"pages":3,"next_offset":None}
    assert e.calls==[0,2,4]

def test_empty_candidate_page_stops(db):
    e=Engine([])
    result=hydration_search_collect(db,e,Item,1,"q",limit=2,**options())
    assert result=={"data":[],"pages":1,"next_offset":None}
    assert e.calls==[0]

def test_short_private_page_stops_without_candidate_count(db):
    e=Engine([1])
    page=hydration_search_page(db,e,Item,1,"q",limit=2,**options())
    assert page=={"data":[],"offset":0,"limit":2,"returned":0,"next_offset":None}

def test_full_page_boundary_and_offset_ceiling(db):
    e=Engine([1,2])
    assert hydration_search_page(db,e,Item,1,"q",limit=2,**options())["next_offset"]==2
    assert hydration_search_page(db,e,Item,1,"q",limit=2,offset=10000,**options())["next_offset"] is None

@pytest.mark.parametrize("offset",[True,1,10001,"2"])
def test_invalid_continuation(offset):
    with pytest.raises(ValueError):
        hydration_collect([{"data":[],"offset":0,"limit":2,"next_offset":offset}])

def test_awaitable_projection_rejected():
    async def project(value):
        return value
    with pytest.raises(TypeError):
        hydration_projection_order([1],{1:"a"},project)
