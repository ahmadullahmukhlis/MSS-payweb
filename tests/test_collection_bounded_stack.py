import pytest
from pyweb.collection_bounded_stack import BoundedStack
def s():
    x=BoundedStack(3);x.extend([1,2]);return x
def test_push():
    x=s();x.push(3)
    with pytest.raises(ValueError): x.push(4)
def test_extend():
    x=s()
    with pytest.raises(ValueError): x.extend([3,4])
    assert x.snapshot()==(1,2)
def test_pop(): assert s().pop()==2
def test_peek(): assert s().peek()==2
def test_size(): assert s().size()==2
def test_remaining(): assert s().remaining()==1
def test_full(): assert BoundedStack(0).full()
def test_empty(): assert BoundedStack(1).empty()
def test_snapshot(): assert s().snapshot()==(1,2)
def test_drain():
    x=s();assert x.drain()==(2,1) and x.empty()
