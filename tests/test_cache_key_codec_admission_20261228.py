import pytest
from itertools import repeat
from pyweb import cache_key_component_codec as m

def test_component_budget_and_unicode():
    for parts in (["a"]*1001,["a"*65537],["\ud800"]):
        with pytest.raises(ValueError):m.key_encode(parts)

def test_decode_admission():
    for key in (None,b"abc","a"*65537,"a","!!!!"):
        with pytest.raises(ValueError):m.key_decode(key)
    assert m.key_decode(m.key_encode(["کابل","a"]))==["کابل","a"]

def test_length_policy_preflight():
    with pytest.raises(ValueError):m.key_require_length(None,250)
    with pytest.raises(ValueError):m.key_require_length(m.key_encode(["a"]),65537)

def test_namespace_validation():
    with pytest.raises(ValueError):m.key_require_scope(m.key_encode(["bad scope","a"]),"bad scope")

def test_inventory_bounds():
    key=m.key_encode(["a"])
    for values in (key,{"x":key},repeat(key)):
        with pytest.raises(ValueError):m.key_group_by_parent(values)
    assert m.key_group_by_parent([key])=={m.key_encode([]):(key,)}
