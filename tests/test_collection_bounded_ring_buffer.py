import pytest
from pyweb.collection_bounded_ring_buffer import RingBuffer
def b():
    x=RingBuffer(2);x.extend([1,2]);return x
def test_push():
    x=b();assert x.push(3)==(1,) and x.snapshot()==(2,3)
def test_extend(): assert RingBuffer(2).extend([1,2,3,4])==(1,2)
def test_size(): assert b().size()==2
def test_full(): assert b().full()
def test_remaining(): assert RingBuffer(2).remaining()==2
def test_snapshot(): assert b().snapshot()==(1,2)
def test_oldest(): assert b().oldest()==1
def test_newest(): assert b().newest()==2
def test_pop():
    x=b();assert x.pop_oldest()==1 and x.size()==1
def test_clear():
    x=b();x.clear()
    with pytest.raises(IndexError): x.oldest()
