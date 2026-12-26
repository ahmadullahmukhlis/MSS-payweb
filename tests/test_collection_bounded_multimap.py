import pytest
from pyweb.collection_bounded_multimap import MultiMap
def m():
    x=MultiMap(limit=3);x.add("a",1);x.add("a",2);return x
def test_add():
    x=m();x.add("b",3)
    with pytest.raises(ValueError): x.add("b",4)
def test_get(): assert m().get("a")==(1,2)
def test_keys(): assert m().keys()==("a",)
def test_count(): assert m().count()==2
def test_remaining(): assert m().remaining()==1
def test_discard():
    x=m();assert x.discard("a",1) and x.count()==1
def test_pop():
    x=m();assert x.pop("a")==(1,2) and x.count()==0
def test_clear():
    x=m();x.clear();assert x.keys()==()
def test_snapshot(): assert m().snapshot()=={"a":(1,2)}
def test_contains(): assert m().contains("a",2) and not m().contains("a",3)
