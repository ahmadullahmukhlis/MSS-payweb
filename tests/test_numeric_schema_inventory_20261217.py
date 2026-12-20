import pytest
from pyweb import database_migration_numeric_precision_contract as m
from unittest.mock import patch
def inventory():return {"a":(10,2),"b":(8,0),"c":(None,None)}

def test_numeric_inventory():
    from sqlalchemy import Numeric,String
    from types import SimpleNamespace
    with patch.object(m,"inspect",return_value=SimpleNamespace(get_columns=lambda *a,**k:[{"name":"x","type":Numeric(5,2)},{"name":"s","type":String()}])):assert m.numeric_inventory(SimpleNamespace(engine=None),"t")=={"x":(5,2)}

def test_validate_precision():
    with pytest.raises(ValueError):
        m.validate_precision(2,3)

def test_integer_digits():
    assert m.integer_digits(10,2)==8

def test_declared_numeric_columns():
    assert m.declared_numeric_columns(inventory())==("a","b")

def test_unspecified_numeric_columns():
    assert m.unspecified_numeric_columns(inventory())==("c",)

def test_precision_mismatches():
    assert m.precision_mismatches(inventory(),{"a":(12,2)})["a"]["actual"]==(10,2)

def test_precision_changes():
    assert m.precision_changes({"x":(5,2)},{"x":(6,2)})["x"]["after"]==(6,2)

def test_narrowed_capacity():
    assert m.narrowed_capacity({"x":(10,2)},{"x":(10,3)})==("x",)

def test_precision_report():
    with patch.object(m,"numeric_inventory",return_value=inventory()):assert m.precision_report(None,"t",{"a":(10,2)})["mismatches"]=={}

def test_require_precision_report():
    with patch.object(m,"numeric_inventory",return_value=inventory()),pytest.raises(ValueError):m.require_precision_report(None,"t",{"x":(3,2)})
