import pytest
from pyweb import ai_vector_collection_inventory as m
from unittest.mock import patch
def inventory():return {"a":3,"b":0,"c":1}

def test_validate_inventory():
    with pytest.raises(ValueError):
        m.validate_inventory({"a":True})

def test_inventory_total():
    assert m.inventory_total(inventory())==4

def test_empty_collections():
    assert m.empty_collections(inventory())==("b",)

def test_populated_collections():
    assert m.populated_collections(inventory())==("a","c")

def test_inventory_summary():
    assert m.inventory_summary(inventory())=={"collections":3,"records":4,"empty":1}

def test_largest_collections():
    assert m.largest_collections(inventory(),1)==(("a",3),)

def test_filter_inventory():
    assert m.filter_inventory(inventory(),minimum=2)=={"a":3}

def test_inventory_changes():
    assert m.inventory_changes({"a":2},{"a":5})=={"a":3}

def test_inventory_report():
    with patch.object(m,"collection_inventory",return_value=inventory()):assert m.inventory_report(None,allowed=["a","b","c"])["summary"]["records"]==4

def test_require_inventory_limit():
    with pytest.raises(ValueError):
        m.require_inventory_limit(inventory(),3)
