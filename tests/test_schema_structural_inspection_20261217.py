import pytest
from pyweb import schema_introspection as m
from sqlalchemy import create_engine

@pytest.fixture
def db():
    engine=create_engine("sqlite://")
    with engine.begin() as c:
        c.exec_driver_sql("CREATE TABLE parent (id INTEGER PRIMARY KEY, name TEXT NOT NULL UNIQUE)")
        c.exec_driver_sql("CREATE TABLE child (id INTEGER PRIMARY KEY, parent_id INTEGER NOT NULL REFERENCES parent(id), note TEXT DEFAULT 'x')")
        c.exec_driver_sql("CREATE INDEX child_parent ON child(parent_id)")
    yield engine
    engine.dispose()

def test_column_details(db):
    assert m.column_details(db,"child","note")["name"]=="note"

def test_nullable_columns(db):
    assert "note" in m.nullable_columns(db,"child")

def test_required_columns(db):
    assert m.required_columns(db,"child")==("parent_id",)

def test_column_defaults(db):
    assert "note" in m.column_defaults(db,"child")

def test_column_types(db):
    assert m.column_types(db,"child")["note"]=="TEXT"

def test_indexed_columns(db):
    assert m.indexed_columns(db,"child")==("parent_id",)

def test_unique_column_groups(db):
    assert ("name",) in m.unique_column_groups(db,"parent")

def test_referenced_tables(db):
    assert m.referenced_tables(db,"child")==("parent",)

def test_referencing_tables(db):
    assert m.referencing_tables(db,"parent")==("child",)

def test_missing_columns(db):
    assert m.missing_columns(db,"child",["id","missing"])==("missing",)
