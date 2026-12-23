from pyweb.orm_query_exists import *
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

def test_statement_rows(data):
    assert len(statement_rows(data[0],select(data[1])))==3

def test_statement_empty(data):
    assert statement_empty(data[0],select(data[1]).where(data[1].c.id==9))

def test_statement_at_least(data):
    assert statement_at_least(data[0],select(data[1]),2)

def test_statement_at_most(data):
    assert statement_at_most(data[0],select(data[1]),3)

def test_statement_exact_count(data):
    assert statement_exact_count(data[0],select(data[1]),3)

def test_statement_require_range(data):
    assert statement_require_range(data[0],select(data[1]),2,3)==3

def test_statement_one_mapping(data):
    assert statement_one_mapping(data[0],select(data[1]).where(data[1].c.id==1))["amount"]==2

def test_statement_optional_mapping(data):
    assert statement_optional_mapping(data[0],select(data[1]).where(data[1].c.id==9)) is None

def test_statement_scalar_list(data):
    assert set(statement_scalar_list(data[0],select(data[1].c.id)))=={1,2,3}

def test_statement_unique_map(data):
    assert statement_unique_map(data[0],select(data[1]),"id")[2]["amount"]==4
