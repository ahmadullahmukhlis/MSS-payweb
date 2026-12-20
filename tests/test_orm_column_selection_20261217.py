import pytest
from pyweb import database_query_required_columns as m
from types import SimpleNamespace
from unittest.mock import patch
def query():return SimpleNamespace(model=object)
def mapper():return SimpleNamespace(column_attrs={"id":None,"name":None,"secret":None})

def test_mapped_column_names():
    with patch.object(m,"inspect",return_value=mapper()):assert m.mapped_column_names(query())==("id","name","secret")

def test_validate_selection():
    with patch.object(m,"inspect",return_value=mapper()),pytest.raises(ValueError):m.validate_selection(query(),["id","id"])

def test_select_columns():
    with patch.object(m,"inspect",return_value=mapper()),patch.object(m,"selected_columns",return_value="result"):assert m.select_columns(query(),["id"])=="result"

def test_exclude_columns():
    with patch.object(m,"inspect",return_value=mapper()),patch.object(m,"select_columns") as p:m.exclude_columns(query(),["secret"]);assert p.call_args.args[1]==["id","name"]

def test_unknown_columns():
    with patch.object(m,"inspect",return_value=mapper()):assert m.unknown_columns(query(),["id","x"])==("x",)

def test_selection_report():
    with patch.object(m,"inspect",return_value=mapper()):assert m.selection_report(query(),["id"])["omitted"]==("name","secret")

def test_require_selected():
    with patch.object(m,"inspect",return_value=mapper()),pytest.raises(ValueError):m.require_selected(query(),["id"],["name"])

def test_merge_selection():
    with patch.object(m,"inspect",return_value=mapper()):assert m.merge_selection(query(),["id"],["name","id"])==("id","name")

def test_select_groups():
    with patch.object(m,"inspect",return_value=mapper()),patch.object(m,"select_columns") as p:m.select_groups(query(),["id"],["name"]);assert p.call_args.args[1]==("id","name")

def test_select_allowed():
    with patch.object(m,"inspect",return_value=mapper()),pytest.raises(ValueError):m.select_allowed(query(),["secret"],["id"])
