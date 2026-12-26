import pytest
from pyweb.collection_bounded_chunks import *
def test_chunks(): assert chunks(range(5),2)==((0,1),(2,3),(4,))
def test_count(): assert chunk_count(5,2)==3
def test_bounds(): assert chunk_bounds(5,2)==((0,2),(2,4),(4,5))
def test_at():
    assert chunk_at(range(5),2,2)==(4,)
    with pytest.raises(IndexError): chunk_at([],2,0)
def test_map(): assert chunk_map(range(5),2,sum)==(1,5,4)
def test_full(): assert chunk_full(range(5),2)==((0,1),(2,3))
def test_tail(): assert chunk_tail(range(5),2)==(4,)
def test_index(): assert chunk_index(5,2)==(2,1)
def test_flatten(): assert chunk_flatten([[1],[2,3]])==(1,2,3)
def test_balanced(): assert chunk_balanced(range(5),2)==((0,1,2),(3,4))
