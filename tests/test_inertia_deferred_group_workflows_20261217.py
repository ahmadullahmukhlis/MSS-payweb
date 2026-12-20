import pytest
from pyweb import inertia_deferred_group_contract as m
def load():return 1

def test_validate_groups():
    with pytest.raises(ValueError):m.validate_groups({"a":{"x":load},"b":{"x":load}})

def test_compose_groups():
    assert set(m.compose_groups({"a":{"x":load},"b":{"y":load}}))=={"x","y"}

def test_group_names():
    assert m.group_names({"a":{"x":load}})==("a",)

def test_group_inventory():
    assert m.group_inventory({"a":{"x":load}})=={"a":("x",)}

def test_prop_groups():
    assert m.prop_groups({"a":{"x":load}})=={"x":"a"}

def test_select_groups():
    assert tuple(m.select_groups({"a":{"x":load},"b":{"y":load}},["b"]))==("b",)

def test_select_props():
    assert m.select_props({"a":{"x":load,"y":load}},["y"])=={"a":{"y":load}}

def test_group_changes():
    assert m.group_changes({"a":{"x":load}},{"b":{"x":load}})["moved"]==("x",)

def test_group_report():
    assert m.group_report({"a":{"x":load}})["props"]==1

def test_require_group_props():
    with pytest.raises(ValueError):m.require_group_props({"a":{"x":load}},["y"])
