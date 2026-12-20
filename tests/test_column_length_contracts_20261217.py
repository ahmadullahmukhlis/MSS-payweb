import pytest
from pyweb import database_migration_column_length_audit as m
from unittest.mock import patch
def inventory():return {"name":100,"code":8,"text":None}

def test_length_inventory():
    from sqlalchemy import String
    from types import SimpleNamespace
    with patch.object(m,"inspect",return_value=SimpleNamespace(get_columns=lambda *a,**k:[{"name":"x","type":String(5)}])):assert m.length_inventory(SimpleNamespace(engine=None),"t")=={"x":5}

def test_declared_lengths():
    assert m.declared_lengths(inventory())=={"name":100,"code":8}

def test_unspecified_lengths():
    assert m.unspecified_lengths(inventory())==("text",)

def test_length_mismatches():
    assert m.length_mismatches(inventory(),{"code":9})["code"]["actual"]==8

def test_length_changes():
    assert m.length_changes({"a":None},{})=={"a":{"before":None,"after":None}}

def test_shortened_columns():
    assert m.shortened_columns({"x":10},{"x":9})==("x",)

def test_newly_bounded_columns():
    assert m.newly_bounded_columns({"x":None},{"x":10})==("x",)

def test_validate_text_lengths():
    assert m.validate_text_lengths({"code":"abc"},{"code":2})=={"code":{"length":3,"maximum":2}}

def test_length_report():
    with patch.object(m,"length_inventory",return_value=inventory()):assert m.length_report(None,"t",{"code":8})["mismatches"]=={}

def test_require_length_report():
    with patch.object(m,"length_inventory",return_value=inventory()),pytest.raises(ValueError):m.require_length_report(None,"t",{"code":9})
