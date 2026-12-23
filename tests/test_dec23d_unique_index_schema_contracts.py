from pyweb.database_unique_schema_invariants import *
import pytest
from sqlalchemy import create_engine
from types import SimpleNamespace
@pytest.fixture
def db():
    e=create_engine("sqlite://")
    with e.begin() as c:
        c.exec_driver_sql("CREATE TABLE item (id INTEGER PRIMARY KEY, email TEXT UNIQUE, org INTEGER, name TEXT, UNIQUE(org,name))")
        c.exec_driver_sql("CREATE UNIQUE INDEX ix_item_name ON item(name)")
    yield SimpleNamespace(engine=e)
    e.dispose()

def test_unique_inventory(db):
    assert any(r["kind"]=="index" for r in unique_inventory(db,"item"))

def test_unique_column_groups(db):
    assert frozenset({"email"}) in unique_column_groups(db,"item")

def test_unique_require_groups(db):
    assert unique_require_groups(db,"item",[["email"],["org","name"]])

def test_unique_ordered_keys(db):
    assert ("org","name") in unique_ordered_keys(db,"item")

def test_unique_nullable_columns(db):
    assert any("email" in r["nullable"] for r in unique_nullable_columns(db,"item"))

def test_unique_named_index(db):
    assert unique_named_index(db,"item","ix_item_name")["columns"]==("name",)

def test_unique_schema_report(db):
    assert "item" in unique_schema_report(db,["item"])

def test_unique_schema_changes(db):
    assert unique_schema_changes(unique_inventory(db,"item"),unique_inventory(db,"item"))["removed"]==()

def test_unique_require_no_regression(db):
    assert unique_require_no_regression(unique_inventory(db,"item"),unique_inventory(db,"item"))["added"]==()

def test_unique_require_schema(db):
    assert unique_require_schema(db,{"item":[["email"]]})=={"item":True}
