import pytest
from pyweb import database_query_projection_budget as m
from unittest.mock import patch
def rows():return [{"id":1,"name":"a"},{"id":2,"name":"b"}]

def test_projection_names():
    from types import SimpleNamespace
    with patch.object(m,"inspect",return_value=SimpleNamespace(column_attrs={"id":None})):assert m.projection_names(SimpleNamespace(model=object),["id"])==("id",)

def test_bounded_projection():
    with patch.object(m,"projection_names",return_value=("id",)),patch.object(m,"project",return_value=[{"id":1}]):assert m.bounded_projection(None,["id"])==[{"id":1}]

def test_project_values():
    with patch.object(m,"bounded_projection",return_value=[{"id":1}]):assert m.project_values(None,"id")==[1]

def test_project_pairs():
    with patch.object(m,"bounded_projection",return_value=rows()):assert m.project_pairs(None,"id","name")==[(1,"a"),(2,"b")]

def test_project_mapping():
    with patch.object(m,"project_pairs",return_value=[(1,"a"),(1,"b")]),pytest.raises(ValueError):m.project_mapping(None,"id","name")

def test_project_one():
    with patch.object(m,"bounded_projection",return_value=[{"id":1}]):assert m.project_one(None,["id"])=={"id":1}

def test_project_optional():
    with patch.object(m,"bounded_projection",return_value=[]):assert m.project_optional(None,["id"]) is None

def test_projection_null_counts():
    assert m.projection_null_counts([{"id":1,"x":None}],["id","x"])=={"id":0,"x":1}

def test_projection_report():
    with patch.object(m,"projection_names",return_value=("id",)),patch.object(m,"project",return_value=[{"id":1}]):assert m.projection_report(None,["id"])["count"]==1

def test_require_nonnull_projection():
    with patch.object(m,"projection_report",return_value={"nulls":{"id":1},"rows":[{"id":None}]}),pytest.raises(ValueError):m.require_nonnull_projection(None,["id"])
