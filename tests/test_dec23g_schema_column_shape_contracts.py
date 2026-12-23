import pytest
from pyweb.database_schema_column_type_contract import *

def test_column_shape_inventory(db):
    assert column_shape_inventory(db,"items")["name"]["length"]==30

def test_column_shape_requirements():
    assert column_shape_requirements({"name":{"length":30}})=={"name":{"length":30}}

def test_column_shape_mismatches(db):
    assert column_shape_mismatches(db,"items",{"name":{"length":30}})=={}

def test_require_column_shapes(db):
    assert require_column_shapes(db,"items",{"name":{"nullable":False}})

def test_column_shape_diff():
    assert column_shape_diff({},{"a":{"nullable":True}})["a"]["before"] is None

def test_column_shapes_batch(db):
    assert column_shapes_batch(db,{"items":{"name":{"length":30}}})=={"items":{}}

def test_require_column_shape_batch(db):
    assert require_column_shape_batch(db,{"items":{"name":{"length":30}}})=={"items":{}}

def test_column_numeric_scales(db):
    assert column_numeric_scales(db,"items")["amount"]=={"precision":10,"scale":2}

def test_column_nullable_fields(db):
    assert "amount" in column_nullable_fields(db,"items")

def test_column_shape_report(db):
    assert column_shape_report(db,"items",{"name":{"length":50}})["valid"] is False

from sqlalchemy import create_engine
from types import SimpleNamespace
@pytest.fixture
def db():
    engine=create_engine("sqlite://")
    with engine.begin() as c: c.exec_driver_sql("CREATE TABLE items (name VARCHAR(30) NOT NULL, amount NUMERIC(10,2))")
    yield SimpleNamespace(engine=engine)
    engine.dispose()
def test_missing_field(db):
    with pytest.raises(ValueError): require_column_shapes(db,"items",{"unknown":{"nullable":True}})
def test_wrong_precision(db):
    assert column_shape_mismatches(db,"items",{"amount":{"precision":12}})
