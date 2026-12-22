from pyweb import database_schema_release_gate as m
import pytest
from sqlalchemy import create_engine,text
from types import SimpleNamespace
@pytest.fixture
def db():
    engine=create_engine('sqlite://')
    try:
        with engine.begin() as c: c.execute(text('create table items (id integer primary key, name text)'))
        yield SimpleNamespace(engine=engine)
    finally: engine.dispose()
policy={'tables':{'items':['id','name']},'primary_keys':{'items':['id']}}

def test_schema_release_document(db):
    assert m.schema_release_document(**policy)['tables']['items']==('id','name')

def test_schema_release_digest(db):
    assert len(m.schema_release_digest(policy))==64

def test_schema_release_check(db):
    assert m.schema_release_check(db,policy).ready

def test_schema_release_report(db):
    assert m.schema_release_report(m.schema_release_check(db,policy))['ready']

def test_schema_release_require(db):
    assert m.schema_release_require(db,policy).ready

def test_schema_release_merge(db):
    assert m.schema_release_merge(policy,policy)['tables']=={'items':('id','name')}

def test_schema_release_changes(db):
    assert m.schema_release_changes(policy,policy)['changed']==()

def test_schema_release_fleet(db):
    assert m.schema_release_fleet({'a':db},policy)['a'].ready

def test_schema_release_fleet_require(db):
    assert m.schema_release_fleet_require({'a':db},policy)['a'].ready

def test_schema_release_fleet_report(db):
    assert m.schema_release_fleet_report({'a':db},policy)['ready']

def test_conflicting_keys():
    with pytest.raises(ValueError): m.schema_release_merge(policy,{'tables':{'items':['name']},'primary_keys':{'items':['name']}})
