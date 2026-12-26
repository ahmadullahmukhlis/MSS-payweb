from unittest.mock import Mock
import pytest
from sqlalchemy.orm import Mapped,mapped_column
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pyweb import Database
from pyweb.database import Model
from pyweb.scout import MeiliEngine
from pyweb.scout_structured_api import structured_search_router

class SearchItem(Model):
    __tablename__="test_structured_search_item"
    id:Mapped[int]=mapped_column(primary_key=True)
    owner:Mapped[int]
    title:Mapped[str]

@pytest.fixture
def setup():
    db=Database("sqlite://")
    SearchItem.__table__.create(db.engine)
    with db.transaction() as s:s.add_all([SearchItem(id=1,owner=1,title="one"),SearchItem(id=2,owner=2,title="private")])
    e=object.__new__(MeiliEngine)
    e.filterable=frozenset({"price","secret"});e.sortable=frozenset({"price"})
    e.search=Mock(return_value=[{"id":"2"},{"id":"1"}])
    policy=Mock(return_value=True)
    app=FastAPI()
    app.include_router(structured_search_router(db,e,SearchItem,lambda:1,scope=lambda u:SearchItem.owner==u,
        project=lambda item:{"id":item.id,"title":item.title},authorize=policy,filterable=["price"],sortable=["price"]))
    with TestClient(app) as c:yield c,e,policy
    db.engine.dispose()

def post(c,**options):
    return c.post("/search/structured",json={"q":"one",**options})

def test_database_scope(setup):
    c,e,p=setup
    r=post(c)
    assert r.status_code==200 and r.json()["items"]==[{"id":1,"title":"one"}]
    assert r.headers["Cache-Control"]=="private, no-store"
    assert e.search.call_args.kwargs["fields"]==["id"]

def test_filter_and_sort(setup):
    c,e,p=setup
    r=post(c,filters=[{"field":"price","operator":">=","value":3}],sort=[{"field":"price","direction":"desc"}])
    assert r.status_code==200
    args=e.search.call_args.kwargs
    assert args["filters"][0].value==3 and args["sort"][0].direction=="desc"

def test_or_group(setup):
    c,e,p=setup
    assert post(c,filters=[[{"field":"price","operator":"=","value":1},{"field":"price","operator":"=","value":2}]]).status_code==200
    assert len(e.search.call_args.kwargs["filters"][0])==2

def test_hidden_filter(setup):
    c,e,p=setup
    assert post(c,filters=[{"field":"secret","operator":"=","value":1}]).status_code==422
    e.search.assert_not_called()

def test_bad_sort(setup):
    c,e,p=setup
    assert post(c,sort=[{"field":"secret"}]).status_code==422
    e.search.assert_not_called()

def test_duplicate_json(setup):
    c,e,p=setup
    r=c.post("/search/structured",content='{"q":"one","q":"two"}',headers={"Content-Type":"application/json"})
    assert r.status_code==400 or r.status_code==422
    e.search.assert_not_called()

def test_strict_limit(setup):
    c,e,p=setup
    assert post(c,limit=True).status_code==422
    e.search.assert_not_called()

def test_denied(setup):
    c,e,p=setup;p.return_value=False
    assert post(c).status_code==403
    e.search.assert_not_called()

def test_invalid_provider_hit(setup):
    c,e,p=setup;e.search.return_value=[{"id":"01"}]
    assert post(c).status_code==502

def test_no_unauthorized_count(setup):
    c,e,p=setup
    r=post(c,limit=2).json()
    assert r["returned"]==1 and r["next_offset"]==2 and "total" not in r
