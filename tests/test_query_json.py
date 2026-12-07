import pytest
from pyweb.query_json import *
from sqlalchemy import JSON
from sqlalchemy.orm import Mapped,mapped_column
from pyweb import Model,Database
class JsonRow(Model):
    __tablename__='test_json_query_rows'
    id:Mapped[int]=mapped_column(primary_key=True)
    data:Mapped[dict]=mapped_column(JSON)
@pytest.fixture
def q():
    db=Database('sqlite://')
    JsonRow.__table__.create(db.engine)
    try:
        with db.transaction() as s:
            JsonRow.create(s,id=1,data={'name':'a','n':1,'ok':True})
            JsonRow.create(s,id=2,data={'name':'b','n':2,'ok':False})
            yield JsonRow.query(s)
    finally:db.engine.dispose()

def test_json_string(q):
    assert json_string(q,'data',['name'],'a').count()==1

def test_json_integer(q):
    assert json_integer(q,'data',['n'],2).count()==1

def test_json_boolean(q):
    assert json_boolean(q,'data',['ok'],True).count()==1

def test_json_number(q):
    assert json_number(q,'data',['n'],2.0).count()==1

def test_json_string_in(q):
    assert json_string_in(q,'data',['name'],['a','b']).count()==2

def test_json_integer_between(q):
    assert json_integer_between(q,'data',['n'],1,2).count()==2

def test_json_string_like(q):
    assert json_string_like(q,'data',['name'],'a%').count()==1

def test_json_order_string(q):
    assert json_order_string(q,'data',['name'],True).first().id==2

def test_json_order_integer(q):
    assert json_order_integer(q,'data',['n'],True).first().id==2

def test_json_pluck_string(q):
    assert json_pluck_string(q.order_by('id'),'data',['name'])==['a','b']

def test_json_pluck_integer(q):
    assert json_pluck_integer(q.order_by('id'),'data',['n'])==[1,2]

def test_json_sql_null(q):
    assert json_sql_null(q,'data').count()==0
