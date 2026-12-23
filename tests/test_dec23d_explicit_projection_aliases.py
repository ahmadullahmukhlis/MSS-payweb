from pyweb.orm_query_projection import *
import pytest
from sqlalchemy import create_engine,select,Column,Integer,Table,MetaData
from sqlalchemy.orm import Session
@pytest.fixture
def data():
    e=create_engine("sqlite://")
    m=MetaData();t=Table("items",m,Column("id",Integer,primary_key=True),Column("amount",Integer))
    m.create_all(e)
    with e.begin() as c: c.execute(t.insert(),[{"id":1,"amount":2},{"id":2,"amount":4},{"id":3,"amount":None}])
    with Session(e) as s: yield s,t
    e.dispose()

def test_projection_inventory(data):
    assert projection_inventory(data[1].c,["id"])==("id",)

def test_projection_aliases(data):
    assert data[0].execute(projection_aliases(select(data[1]),data[1].c,{"value":"amount"})).first().value==2

def test_projection_exclude(data):
    assert list(projection_exclude(select(data[1]),data[1].c,["amount"]).selected_columns.keys())==["id"]

def test_projection_authorized(data):
    assert len(projection_authorized(select(data[1]),data[1].c,["id"],actor="u",authorize=lambda *a:True).selected_columns)==1

def test_projection_records(data):
    assert len(projection_records(data[0],select(data[1])))==3

def test_projection_defaults(data):
    assert data[0].execute(projection_defaults(select(data[1]).where(data[1].c.id==3),data[1].c,{"amount":0})).scalar_one()==0

def test_projection_distinct(data):
    assert projection_distinct(select(data[1]),data[1].c,["amount"])._distinct

def test_projection_order(data):
    assert data[0].execute(projection_order(select(data[1]),data[1].c,{"id":"desc"})).first().id==3

def test_projection_require_fields(data):
    assert projection_require_fields([{"id":1}],["id"])

def test_projection_field_types(data):
    assert projection_field_types([{"id":1}],{"id":int})
