import pytest
from sqlalchemy import MetaData,Table,Column,Integer,String,create_engine
from sqlalchemy.orm import Session
from pyweb.table_query import TableQuery
@pytest.fixture
def query():
    engine=create_engine('sqlite://')
    table=Table('items',MetaData(),Column('id',Integer,primary_key=True),Column('name',String))
    table.create(engine)
    with Session(engine) as s:
        s.execute(table.insert(),[{'id':1,'name':'a'},{'id':2,'name':'b'},{'id':3,'name':None}])
        yield TableQuery(s,table)
    engine.dispose()
def test_where(query): assert query.where('id',2).first()['name']=='b'
def test_where_in(query): assert query.where_in('id',[1,2]).count()==2
def test_where_null(query): assert query.where_null('name').first()['id']==3
def test_select(query): assert query.where('id',1).select('name').first()=={'name':'a'}
def test_order_by(query): assert query.order_by('id',descending=True).first()['id']==3
def test_limit(query): assert query.limit(1).count()==1
def test_offset(query): assert query.order_by('id').offset(1).first()['id']==2
def test_get(query): assert len(query.get())==3
def test_first(query): assert query.limit(0).first() is None
def test_count(query): assert query.count()==3
