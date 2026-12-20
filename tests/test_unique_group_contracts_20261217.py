import pytest
from pyweb import database_schema_unique_column_groups as m
from unittest.mock import patch
def groups():return {frozenset(["a"]),frozenset(["b","c"])}

def test_normalize_groups():
    assert m.normalize_groups([["b","c"],["a"]])==groups()

def test_canonical_groups():
    assert m.canonical_groups(groups())==(("a",),("b","c"))

def test_missing_groups():
    assert m.missing_groups([["a"]],[])==(("a",),)

def test_extra_groups():
    assert m.extra_groups([],groups())==(("a",),("b","c"))

def test_single_unique_columns():
    assert m.single_unique_columns(groups())==("a",)

def test_composite_groups():
    assert m.composite_groups(groups())==(("b","c"),)

def test_groups_containing():
    assert m.groups_containing(groups(),"b")==(("b","c"),)

def test_has_exact_group():
    assert not m.has_exact_group(groups(),["b"])

def test_unique_group_report():
    with patch.object(m,"unique_groups",return_value=groups()):assert m.unique_group_report(None,"t",[["a"]])["extra"]==(("b","c"),)

def test_require_exact_groups():
    with patch.object(m,"unique_groups",return_value=groups()),pytest.raises(ValueError):m.require_exact_groups(None,"t",[["a"]])
