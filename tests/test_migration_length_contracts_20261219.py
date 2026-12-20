import pytest
from pyweb import database_migration_column_length_audit as m
from sqlalchemy import create_engine,MetaData,Table,Column,String,Integer
from types import SimpleNamespace
def db():
    engine=create_engine("sqlite://")
    meta=MetaData()
    Table("items",meta,Column("name",String(30)),Column("count",Integer))
    meta.create_all(engine)
    return SimpleNamespace(engine=engine)

def test_length_inventory():
    assert m.length_inventory(db(),"items")=={"name":30,"count":None}

def test_validate_lengths():
    with pytest.raises(ValueError):m.validate_lengths({"a":True})

def test_length_mismatches():
    assert m.length_risk_mismatches({"a":10},{"a":20})["a"]["expected"]==20

def test_bounded_columns():
    assert m.bounded_columns({"a":10,"b":None})=={"a":10}

def test_unbounded_columns():
    assert m.unbounded_columns({"a":None})==("a",)

def test_narrowing_columns():
    assert m.narrowing_columns({"a":30},{"a":20})==("a",)

def test_widening_columns():
    assert m.widening_columns({"a":10},{"a":20})==("a",)

def test_length_report():
    assert m.length_risk_report(db(),"items",{"name":20})["narrowing"]==("name",)

def test_require_no_narrowing():
    with pytest.raises(ValueError):m.require_no_narrowing(db(),"items",{"name":20})

def test_require_length_report():
    assert not m.require_length_risk_report(db(),"items",{"name":30})["mismatches"]
