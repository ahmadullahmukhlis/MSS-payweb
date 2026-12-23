from pyweb.schema_introspection import *
import pytest
from sqlalchemy import create_engine,text
@pytest.fixture
def db():
    engine=create_engine("sqlite://")
    with engine.begin() as c: c.execute(text("CREATE TABLE items (id INTEGER PRIMARY KEY)"))
    yield engine
    engine.dispose()

def test_table_column_contract(db):
    assert table_column_contract(db,"items")["id"]["type"]=="INTEGER"

def test_schema_column_contracts(db):
    assert set(schema_column_contracts(db))=={"items"}

def test_column_contract_diff(db):
    assert column_contract_diff({"a":1},{"a":2})["changed"]==("a",)

def test_schema_contract_diff(db):
    assert schema_contract_diff({"x":{"a":1}},{"x":{"a":2}})["tables"]["x"]["changed"]==("a",)

def test_schema_missing_tables(db):
    assert schema_missing_tables(db,["items","other"])==("other",)

def test_schema_require_tables(db):
    assert schema_require_tables(db,["items"])

def test_schema_dependency_map(db):
    assert schema_dependency_map(db)=={"items":()}

def test_schema_unindexed_foreign_keys(db):
    assert schema_unindexed_foreign_keys(db,"items")==()

def test_schema_require_columns(db):
    assert schema_require_columns(db,"items",["id"])

def test_schema_table_statistics(db):
    assert schema_table_statistics(db)["items"]["columns"]==1
