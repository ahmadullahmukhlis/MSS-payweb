from pyweb.database_sqlite_schema_snapshot import *
import pytest
@pytest.fixture
def conn():
    c=sqlite3.connect(":memory:");c.execute("CREATE TABLE items (id INTEGER PRIMARY KEY, name TEXT NOT NULL)");c.execute("CREATE INDEX ix_items_name ON items(name)")
    yield c
    c.close()

def test_schema_snapshot_digest(conn):
    assert len(schema_snapshot_digest(conn))==64

def test_schema_table_changes(conn):
    assert schema_table_changes({},schema_snapshot(conn))["added"]==("items",)

def test_schema_column_changes(conn):
    assert schema_column_changes([],schema_columns(conn,"items"))["added"]==("id","name")

def test_schema_index_inventory(conn):
    assert schema_index_inventory(conn,"items")[0]["columns"]==["name"]

def test_schema_require_columns(conn):
    assert schema_require_columns(conn,"items",["id"])==("id",)

def test_schema_require_primary_key(conn):
    assert schema_require_primary_key(conn,"items",["id"])==("id",)

def test_schema_require_index(conn):
    assert schema_require_index(conn,"items",["name"])["name"]=="ix_items_name"

def test_schema_compatibility(conn):
    assert schema_compatibility(schema_snapshot(conn),schema_snapshot(conn))["compatible"]

def test_schema_require_compatible(conn):
    assert schema_require_compatible(schema_snapshot(conn),schema_snapshot(conn))["compatible"]

def test_schema_trigger_inventory(conn):
    assert schema_trigger_inventory(conn)==()
