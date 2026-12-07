import pytest
from pyweb.schema_introspection import *
from sqlalchemy import create_engine
@pytest.fixture
def db():
    engine=create_engine("sqlite://")
    with engine.begin() as c:
        c.exec_driver_sql("CREATE TABLE parent (id INTEGER PRIMARY KEY)")
        c.exec_driver_sql("CREATE TABLE child (id INTEGER PRIMARY KEY, parent_id INTEGER REFERENCES parent(id), label TEXT UNIQUE)")
        c.exec_driver_sql("CREATE INDEX ix_child_parent ON child(parent_id)")
        c.exec_driver_sql("CREATE VIEW v_child AS SELECT id FROM child")
    try:yield engine
    finally:engine.dispose()

def test_table_names(db):
    assert table_names(db)==['child','parent']

def test_view_names(db):
    assert view_names(db)==['v_child']

def test_table_exists(db):
    assert table_exists(db,'parent')

def test_view_exists(db):
    assert view_exists(db,'v_child')

def test_columns(db):
    assert columns(db,'parent')[0]['name']=='id'

def test_column_names(db):
    assert column_names(db,'child')==['id','parent_id','label']

def test_column_exists(db):
    assert not column_exists(db,'child','missing')

def test_primary_key(db):
    assert primary_key(db,'parent')==['id']

def test_foreign_keys(db):
    assert foreign_keys(db,'child')[0]['referred_table']=='parent'

def test_unique_constraints(db):
    assert unique_constraints(db,'child')[0]['column_names']==['label']

def test_indexes(db):
    assert indexes(db,'child')[0]['name']=='ix_child_parent'

def test_schema_snapshot(db):
    assert schema_snapshot(db)['child']['primary_key']==['id']
