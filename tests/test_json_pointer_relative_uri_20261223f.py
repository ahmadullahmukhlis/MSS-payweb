import pytest
from pyweb import validation_json_pointer_contract as m

def test_fragment():
    assert m.pointer_uri_fragment("/café/~0")=="#/caf%C3%A9/~0"
def test_from_fragment():
    assert m.pointer_from_fragment("#/caf%C3%A9/~0")=="/café/~0"
    with pytest.raises(ValueError):
        m.pointer_from_fragment("#/%ZZ")
def test_relative_parse():
    assert m.relative_pointer_parse("2/x")==(2,"/x")
def test_absolute():
    assert m.relative_pointer_absolute("/a/0","1/1")=="/a/1"
def test_resolve():
    assert m.relative_pointer_resolve({"a":[10,20]},"/a/0","0#")==0
    assert m.relative_pointer_resolve({"a":[10,20]},"/a/0","1/1")==20
def test_ancestor():
    assert m.pointer_common_ancestor("/a/b","/a/c")=="/a"
def test_children():
    assert m.pointer_children({"a/b":1})==("/a~1b",)
def test_walk():
    assert tuple(m.pointer_walk({"a":[1]}))==("","/a","/a/0")
    with pytest.raises(ValueError):
        tuple(m.pointer_walk({"a":[1]},maximum_nodes=2))
def test_leaves():
    assert m.pointer_leaf_inventory({"a":[1]})==("/a/0",)
def test_require():
    with pytest.raises(KeyError):
        m.pointer_require_paths({"a":1},["/b"])
