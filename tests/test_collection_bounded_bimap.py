import pytest
from pyweb.collection_bounded_bimap import BiMap
def b():
    x=BiMap(2);x.add("a",1);return x
def test_add():
    x=b();x.add("b",2)
    with pytest.raises(ValueError): x.add("c",3)
    with pytest.raises(ValueError): x.add("z",1)
def test_get(): assert b().get("a")==1
def test_reverse(): assert b().reverse(1)=="a"
def test_has_key(): assert b().has_key("a")
def test_has_value(): assert not b().has_value(2)
def test_remove_key():
    x=b();assert x.remove_key("a")==1 and not x.has_value(1)
def test_remove_value():
    x=b();assert x.remove_value(1)=="a" and not x.has_key("a")
def test_size(): assert b().size()==1
def test_snapshot(): assert b().snapshot()=={"a":1}
def test_clear():
    x=b();x.clear();assert x.size()==0 and not x.has_value(1)
