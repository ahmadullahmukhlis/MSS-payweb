import pytest
from types import SimpleNamespace
from sqlalchemy import create_engine,text
from pyweb.database_schema_release_gate import schema_gate
@pytest.fixture
def db():
    e=create_engine('sqlite://')
    with e.begin() as c: c.execute(text('CREATE TABLE users (id INTEGER PRIMARY KEY, name TEXT)'))
    yield SimpleNamespace(engine=e)
    e.dispose()
def run(db,**kw):
    args=dict(tables={'users':['id','name']},primary_keys={'users':['id']})
    args.update(kw)
    return schema_gate(db,**args)

def test_ready(db):
    assert run(db).ready

def test_missing_table(db):
    assert not run(db,tables={'missing':['id']},primary_keys={}).ready

def test_missing_column(db):
    assert run(db,tables={'users':['id','email']}).tables['users']['missing_columns']==['email']

def test_wrong_key(db):
    assert not run(db,primary_keys={'users':['name']}).ready

def test_gate_failure(db):
    with pytest.raises(RuntimeError): run(db,primary_keys={'users':['name']}).require()

def test_gate_success(db):
    assert run(db).require() is None

def test_unknown_key_table(db):
    with pytest.raises(ValueError): run(db,primary_keys={'other':['id']})

def test_duplicate_column(db):
    with pytest.raises(ValueError): run(db,tables={'users':['id','id']})

def test_empty_tables(db):
    with pytest.raises(ValueError): run(db,tables={},primary_keys={})

def test_key_subset(db):
    with pytest.raises(ValueError): run(db,primary_keys={'users':['unknown']})
