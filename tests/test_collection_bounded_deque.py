import pytest
from pyweb.collection_bounded_deque import BoundedDeque
def d():
    x=BoundedDeque(3);x.append(1);x.append(2);return x
def test_append():
    x=d();x.append(3)
    with pytest.raises(ValueError): x.append(4)
def test_left():
    x=d();x.appendleft(0);assert x.snapshot()==(0,1,2)
def test_pop(): assert d().pop()==2
def test_popleft(): assert d().popleft()==1
def test_first(): assert d().first()==1
def test_last(): assert d().last()==2
def test_size(): assert d().size()==2
def test_full(): assert BoundedDeque(0).full()
def test_snapshot(): assert d().snapshot()==(1,2)
def test_rotate():
    x=d();x.rotate(1);assert x.snapshot()==(2,1)
