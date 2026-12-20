import pytest
from pyweb import database_migration_numeric_precision_contract as m
from sqlalchemy import create_engine,MetaData,Table,Column,Numeric,Integer
from types import SimpleNamespace
def db():
    engine=create_engine("sqlite://")
    meta=MetaData()
    Table("items",meta,Column("amount",Numeric(12,2)),Column("count",Integer))
    meta.create_all(engine)
    return SimpleNamespace(engine=engine)

def test_validate_precision():
    with pytest.raises(ValueError):m.validate_precision(2,3)

def test_precision_inventory():
    assert m.precision_inventory(db(),"items")=={"amount":(12,2)}

def test_validate_contract():
    assert m.validate_contract({"a":[12,2]})=={"a":(12,2)}

def test_integer_digits():
    assert m.integer_digits(12,2)==10

def test_precision_mismatches():
    assert m.precision_mismatches({},{"a":(12,2)})["a"]["actual"] is None

def test_scale_reductions():
    assert m.scale_reductions({"a":(12,2)},{"a":(12,1)})==("a",)

def test_integer_reductions():
    assert m.integer_reductions({"a":(12,2)},{"a":(12,3)})==("a",)

def test_precision_report():
    assert m.precision_risk_report(db(),"items",{"amount":(10,2)})["integer_reductions"]==("amount",)

def test_require_no_reductions():
    with pytest.raises(ValueError):m.require_no_reductions(db(),"items",{"amount":(12,1)})

def test_require_precision_report():
    assert not m.require_precision_risk_report(db(),"items",{"amount":(12,2)})["mismatches"]
