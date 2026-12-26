import pytest
from pyweb.collection_disjoint_groups import DisjointGroups
def g():
    x=DisjointGroups("abcd")
    x.union("a","b")
    return x
def test_representative(): assert g().representative("b")=="a"
def test_union():
    x=g()
    assert x.union("b","c") and not x.union("a","c")
def test_connected(): assert g().connected("a","b") and not g().connected("a","c")
def test_group_size(): assert g().group_size("b")==2
def test_count(): assert g().count()==3
def test_size():
    assert g().size()==4
    with pytest.raises(ValueError): DisjointGroups(range(4),limit=3)
def test_contains(): assert g().contains("a") and not g().contains("z")
def test_groups(): assert g().groups()==(("a","b"),("c",),("d",))
def test_members():
    assert g().members("b")==("a","b")
    with pytest.raises(KeyError): g().members("z")
def test_singletons(): assert g().singletons()==("c","d")
