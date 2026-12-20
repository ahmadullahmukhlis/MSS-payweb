import pytest
from pyweb import database_view_inventory_contract as m
from unittest.mock import patch
from types import SimpleNamespace
def db():return SimpleNamespace(engine=None)
class Inspector:
    def get_view_names(self,**kw):return ["b","a"]
    def get_view_definition(self,name,**kw):return "SELECT 1" if name=="a" else "SELECT 2"

def test_view_names():
    with patch.object(m,"inspect",return_value=Inspector()):assert m.view_names(db())==("a","b")

def test_validate_view_selection():
    with pytest.raises(ValueError):
        m.validate_view_selection(["a","a"])

def test_missing_views():
    with patch.object(m,"inspect",return_value=Inspector()):assert m.missing_views(db(),["c"])==("c",)

def test_extra_views():
    with patch.object(m,"inspect",return_value=Inspector()):assert m.extra_views(db(),["a"])==("b",)

def test_view_definition():
    with patch.object(m,"inspect",return_value=Inspector()):assert m.view_definition(db(),"a")=="SELECT 1"

def test_definition_inventory():
    with patch.object(m,"inspect",return_value=Inspector()):assert m.definition_inventory(db(),["a","c"])=={"a":"SELECT 1","c":None}

def test_definition_mismatches():
    with patch.object(m,"inspect",return_value=Inspector()):assert m.definition_mismatches(db(),{"a":"SELECT 3"})["a"]["actual"]=="SELECT 1"

def test_view_changes():
    assert m.view_changes({"a":"x"},{"a":"y","b":"z"})["changed"]==("a",)

def test_view_report():
    with patch.object(m,"inspect",return_value=Inspector()):assert m.view_report(db(),["a","c"])["missing"]==("c",)

def test_require_view_definitions():
    with patch.object(m,"inspect",return_value=Inspector()),pytest.raises(ValueError):m.require_view_definitions(db(),{"a":"SELECT 4"})
