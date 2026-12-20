import pytest
from pyweb import database_schema_primary_key_contract as m
from unittest.mock import patch
def keys():return {"users":("id",),"links":("left","right"),"logs":()}

def test_primary_key_inventory():
    from types import SimpleNamespace
    class Inspector:
        def has_table(self,*a,**kw):return True
        def get_pk_constraint(self,*a,**kw):return {"constrained_columns":["id"]}
    with patch.object(m,"inspect",return_value=Inspector()):assert m.primary_key_inventory(SimpleNamespace(engine=None),["users"])=={"users":("id",)}

def test_single_key_tables():
    assert m.single_key_tables(keys())==("users",)

def test_composite_key_tables():
    assert m.composite_key_tables(keys())==("links",)

def test_keyless_tables():
    assert m.keyless_tables(keys())==("logs",)

def test_missing_tables():
    assert m.missing_tables({"x":None})==("x",)

def test_key_columns():
    assert m.key_columns(keys(),"links")==("left","right")

def test_require_primary_keys():
    with patch.object(m,"check_primary_keys",return_value={"users":{}}),pytest.raises(RuntimeError):m.require_primary_keys(None,{"users":["id"]})

def test_primary_key_changes():
    assert m.primary_key_changes({"x":("id",)},{"x":("id","v")})["x"]["after"]==("id","v")

def test_primary_key_summary():
    assert m.primary_key_summary(keys())["composite"]==("links",)

def test_primary_key_report():
    with patch.object(m,"primary_key_inventory",return_value=keys()):assert m.primary_key_report(None,["users"])["summary"]["single"]==("users",)
