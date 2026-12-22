from pyweb.database_sqlite_schema_snapshot import *

import pytest

@pytest.fixture
def db():
    connection=sqlite3.connect(':memory:')
    connection.executescript('CREATE TABLE parent(id INTEGER PRIMARY KEY,label TEXT NOT NULL); CREATE TABLE child(parent_id INTEGER REFERENCES parent(id) ON DELETE CASCADE); CREATE INDEX child_parent_idx ON child(parent_id); CREATE VIEW parent_view AS SELECT id FROM parent;')
    try:
        yield connection
    finally:
        connection.close()

def test_schema_tables(db):
    assert schema_tables(db) == ['child','parent']


def test_schema_views(db):
    assert schema_views(db) == ['parent_view']


def test_schema_columns(db):
    assert schema_columns(db,'parent') == [{'name':'id','type':'INTEGER','notnull':False,'default':None,'pk':1},{'name':'label','type':'TEXT','notnull':True,'default':None,'pk':0}]


def test_schema_primary_key(db):
    assert schema_primary_key(db,'parent') == ['id']


def test_schema_indexes(db):
    assert schema_indexes(db,'child') == [{'name':'child_parent_idx','unique':False,'origin':'c','partial':False}]


def test_schema_index_columns(db):
    assert schema_index_columns(db,'child_parent_idx') == ['parent_id']


def test_schema_foreign_keys(db):
    assert schema_foreign_keys(db,'child') == [{'id':0,'sequence':0,'table':'parent','from':'parent_id','to':'id','on_update':'NO ACTION','on_delete':'CASCADE'}]


def test_schema_definition(db):
    assert schema_definition(db,'missing') == None


def test_schema_missing_tables(db):
    assert schema_missing_tables(db,['parent','missing']) == ['missing']


def test_schema_snapshot(db):
    assert schema_snapshot(db) == {'child':{'columns':schema_columns(db,'child'),'primary_key':[],'indexes':schema_indexes(db,'child'),'foreign_keys':schema_foreign_keys(db,'child')},'parent':{'columns':schema_columns(db,'parent'),'primary_key':['id'],'indexes':[],'foreign_keys':[]}}
