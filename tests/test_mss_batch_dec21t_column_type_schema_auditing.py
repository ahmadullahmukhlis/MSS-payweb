from pyweb import database_schema_column_type_contract as m
from sqlalchemy import create_engine,Integer,String
from types import SimpleNamespace
import pytest
@pytest.fixture
def db():
    e=create_engine('sqlite://')
    with e.begin() as c: c.exec_driver_sql('CREATE TABLE items(id INTEGER PRIMARY KEY, label VARCHAR(30))')
    yield SimpleNamespace(engine=e)
    e.dispose()

def test_column_type_inventory(db):
    assert m.column_type_inventory(db,'items')['label']=='VARCHAR(30)'

def test_column_type_names(db):
    assert m.column_type_names(db,'items')['id']=='INTEGER'

def test_columns_of_type(db):
    assert m.columns_of_type(db,'items',Integer)==('id',)

def test_column_type_report(db):
    assert m.column_type_report(db,'items',{'id':Integer})['valid']

def test_column_types_ready(db):
    assert not m.column_types_ready(db,'items',{'id':String})

def test_column_type_changes(db):
    assert m.column_type_changes({'id':'INTEGER'},{'id':'BIGINT'})=={'id':{'before':'INTEGER','after':'BIGINT'}}

def test_column_type_batch(db):
    assert 'items' in m.column_type_batch(db,['items'])

def test_column_type_batch_report(db):
    assert m.column_type_batch_report(db,{'items':{'id':Integer}})['items']['valid']

def test_require_column_type_batch(db):
    assert 'items' in m.require_column_type_batch(db,{'items':{'id':Integer}})

def test_column_string_lengths(db):
    assert m.column_string_lengths(db,'items')=={'label':30}
