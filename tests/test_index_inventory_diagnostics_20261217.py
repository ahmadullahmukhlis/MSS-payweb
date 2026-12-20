import pytest
from pyweb import database_index_inventory as m
from unittest.mock import patch
def rows():return [{"name":"ix_a","columns":["a","b"],"unique":False},{"name":"uq_b","columns":["b"],"unique":True}]

def test_index_names():
    assert m.index_names(rows())==("ix_a","uq_b")

def test_unique_indexes():
    assert m.unique_indexes(rows())[0]["name"]=="uq_b"

def test_indexes_for_column():
    assert m.indexes_for_column(rows(),"b")==("ix_a","uq_b")

def test_leading_indexes():
    assert m.leading_indexes(rows(),["b"])==("uq_b",)

def test_exact_indexes():
    assert m.exact_indexes(rows(),["b"],unique=True)==("uq_b",)

def test_unindexed_columns():
    assert m.unindexed_columns(rows(),["a","c"])==("c",)

def test_duplicate_index_groups():
    assert m.duplicate_index_groups(rows()+[{"name":"ix_copy","columns":["a","b"],"unique":False}])==(("ix_a","ix_copy"),)

def test_index_report():
    with patch.object(m,"index_inventory",return_value=rows()):assert m.index_report(None,"t")["unique_count"]==1

def test_missing_index_names():
    assert m.missing_index_names(rows(),["ix_a","ix_c"])==("ix_c",)

def test_require_index_prefix():
    with patch.object(m,"index_inventory",return_value=rows()),pytest.raises(ValueError):m.require_index_prefix(None,"t",["c"])
