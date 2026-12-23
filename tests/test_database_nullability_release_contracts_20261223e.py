import pytest
from types import SimpleNamespace
from sqlalchemy import create_engine, text
from pyweb import database_schema_nullability_audit as m
@pytest.fixture
def db():
    engine=create_engine('sqlite://')
    with engine.begin() as c:c.execute(text('CREATE TABLE items (id INTEGER NOT NULL, label TEXT NULL)'))
    yield SimpleNamespace(engine=engine)
    engine.dispose()

def test_nullability_contract(db):
    assert m.nullability_contract({'id':False})=={'id':False}

def test_nullability_contracts(db):
    with pytest.raises(ValueError):m.nullability_contracts({'items':{}})

def test_nullability_batch_audit(db):
    assert m.nullability_batch_audit(db,{'items':{'id':False}})=={'items':{}}

def test_nullability_batch_require(db):
    with pytest.raises(ValueError):m.nullability_batch_require(db,{'items':{'id':True}})

def test_nullability_batch_snapshot(db):
    assert m.nullability_batch_snapshot(db,['items'])['items']['id'] is False

def test_nullability_snapshot_changes(db):
    assert m.nullability_snapshot_changes({'t':{'x':True}},{'t':{'x':False}})['t']['changed']['x']['after'] is False

def test_nullability_tightening_plan(db):
    assert m.nullability_tightening_plan({'t':{'x':True}},{'t':{'x':False}})=={'t':('x',)}

def test_nullability_require_no_tightening(db):
    with pytest.raises(ValueError):m.nullability_require_no_tightening({'t':{'x':True}},{'t':{'x':False}})

def test_nullability_require_known(db):
    assert m.nullability_require_known(db,['items'])['items']['label'] is True

def test_nullability_batch_report(db):
    assert m.nullability_batch_report(db,{'items':{'id':True}})['mismatch_count']==1
