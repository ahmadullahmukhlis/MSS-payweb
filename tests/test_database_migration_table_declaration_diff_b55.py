import pytest
from sqlalchemy import text,MetaData,Table,Column,Integer
from pyweb.database import Database
from pyweb.database_migration_table_declaration_diff import compare_columns as compare
@pytest.fixture
def db():
    d=Database('sqlite://')
    with d.engine.begin() as c:
        c.execute(text('CREATE TABLE a (id INTEGER, extra INTEGER)'))
        c.execute(text('CREATE TABLE b (id INTEGER)'))
    yield d;d.engine.dispose()
def meta(*tables):
    m=MetaData()
    for name,columns in tables:Table(name,m,*(Column(n,Integer) for n in columns))
    return m

def test_contract_1(db):
    assert compare(db,meta(('a',['id','extra'])))==[]

def test_contract_2(db):
    assert compare(db,meta(('a',['id'])))==[{'table':'a','missing_columns':[],'extra_columns':['extra']}]

def test_contract_3(db):
    assert compare(db,meta(('a',['id','missing'])))==[{'table':'a','missing_columns':['missing'],'extra_columns':['extra']}]

def test_contract_4(db):
    assert compare(db,meta(('c',['id'])))==[{'table':'c','missing_table':True}]

def test_contract_5(db):
    assert compare(db,meta(('a',['id','extra'])),include_extra_tables=True)==[{'table':'b','extra_table':True}]

def test_contract_6(db):
    assert compare(db,MetaData(),include_extra_tables=True)==[{'table':'a','extra_table':True},{'table':'b','extra_table':True}]

def test_contract_7(db):
    assert compare(db,MetaData())==[]

def test_contract_8(db):
    with pytest.raises(ValueError):compare(db,meta(('a',['id']),('b',['id'])),max_tables=1)

def test_contract_9(db):
    with pytest.raises(ValueError):compare(db,MetaData(),max_tables=1,include_extra_tables=True)

def test_contract_10(db):
    with pytest.raises(ValueError):compare(db,MetaData(),include_extra_tables=1)
