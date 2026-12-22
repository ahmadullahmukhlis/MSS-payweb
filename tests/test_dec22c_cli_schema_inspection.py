import json
import pytest
from sqlalchemy import create_engine,text
from pyweb.cli_schema_inspection import (schema_table_selection,schema_metadata_snapshot,schema_column_inventory,schema_snapshot_digest,schema_snapshot_changes,schema_column_changes,schema_snapshot_summary,require_schema_snapshot,schema_snapshot_json,schema_snapshot_exit_code)

@pytest.fixture
def engine():
    db=create_engine("sqlite://")
    with db.begin() as conn:
        conn.execute(text("CREATE TABLE items (id INTEGER PRIMARY KEY, name TEXT)"))
    yield db
    db.dispose()

def test_selection(engine):
    assert schema_table_selection(engine)==("items",)

def test_snapshot(engine):
    assert "items" in schema_metadata_snapshot(engine)

def test_columns(engine):
    assert schema_column_inventory(schema_metadata_snapshot(engine))["items"]==("id","name")

def test_digest():
    assert len(schema_snapshot_digest({}))==64

def test_changes():
    assert schema_snapshot_changes({},{"x":{}})["added"]==("x",)

def test_column_changes():
    assert schema_column_changes({},{"x":{"columns":[{"name":"id"}]}})["x"]["added"]==("id",)

def test_summary(engine):
    assert schema_snapshot_summary(schema_metadata_snapshot(engine))["columns"]==2

def test_require():
    with pytest.raises(ValueError):
        require_schema_snapshot({},{"x":{}})

def test_json():
    assert json.loads(schema_snapshot_json({}))=={}

def test_exit():
    assert schema_snapshot_exit_code({},{})==0
