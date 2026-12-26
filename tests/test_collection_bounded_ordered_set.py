import pytest
from pyweb.collection_bounded_ordered_set import OrderedSet
def s():
    x=OrderedSet(3);x.update(["a","b","a"]);return x
def test_add():
    x=s();assert not x.add("a") and x.add("c")
    with pytest.raises(ValueError): x.add("d")
def test_update():
    x=s()
    with pytest.raises(ValueError): x.update(["c","d"])
    assert x.snapshot()==("a","b")
def test_discard():
    x=s();assert x.discard("a") and not x.discard("a")
def test_contains(): assert s().contains("a")
def test_size(): assert s().size()==2
def test_snapshot(): assert s().snapshot()==("a","b")
def test_first(): assert s().first()=="a"
def test_last(): assert s().last()=="b"
def test_move():
    x=s();x.move_to_end("a");assert x.snapshot()==("b","a")
def test_clear():
    x=s();x.clear()
    with pytest.raises(IndexError): x.last()
