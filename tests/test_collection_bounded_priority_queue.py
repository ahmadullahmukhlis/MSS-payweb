import pytest
from pyweb.collection_bounded_priority_queue import PriorityQueue
def q():
    x=PriorityQueue(3);x.push("a",2);x.push("b",1);return x
def test_push():
    x=q();x.push("c",1)
    assert x.snapshot()==((1,"b"),(1,"c"),(2,"a"))
    with pytest.raises(ValueError): x.push("d")
def test_pop(): assert q().pop()==(1,"b")
def test_peek(): assert q().peek()==(1,"b")
def test_size(): assert q().size()==2
def test_remaining(): assert q().remaining()==1
def test_full(): assert PriorityQueue(0).full()
def test_empty(): assert PriorityQueue(1).empty()
def test_snapshot(): assert q().snapshot()==((1,"b"),(2,"a"))
def test_drain():
    x=q();assert x.drain()==((1,"b"),(2,"a")) and x.empty()
def test_clear():
    x=q();x.clear();assert x.empty()
