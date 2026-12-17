import pytest
from pyweb import database_schema_nullability_audit as m
from unittest.mock import patch
def columns():return {"id":False,"name":True,"legacy":None}

def test_column_nullability():
    from types import SimpleNamespace
    class Inspector:
        def has_table(self,*a,**k):return True
        def get_columns(self,*a,**k):return [{"name":"id","nullable":False}]
    with patch.object(m,"inspect",return_value=Inspector()):assert m.column_nullability(SimpleNamespace(engine=None),"t")=={"id":False}

def test_nullable_names():
    assert m.nullable_names(columns())==("name",)

def test_nonnull_names():
    assert m.nonnull_names(columns())==("id",)

def test_unknown_nullability():
    assert m.unknown_nullability(columns())==("legacy",)

def test_missing_columns():
    assert m.missing_columns(columns(),["id","missing"])==("missing",)

def test_nullability_changes():
    assert m.nullability_changes({"x":True},{"x":False})=={"x":{"before":True,"after":False}}

def test_nullability_summary():
    assert m.nullability_summary(columns())["nonnull"]==("id",)

def test_require_nullability():
    with patch.object(m,"nullability_mismatches",return_value={"id":{}}),pytest.raises(ValueError):m.require_nullability(None,"t",{"id":False})

def test_nullability_report():
    with patch.object(m,"column_nullability",return_value=columns()):assert m.nullability_report(None,"t")["nullable"]==("name",)

def test_tightened_columns():
    assert m.tightened_columns({"a":True,"b":False},{"a":False,"b":True})==("a",)
