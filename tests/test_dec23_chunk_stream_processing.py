import pytest
from pyweb import batch_chunks as c


def test_streaming_batch_operations():
    assert list(c.weighted_chunks([2,3,4,1], lambda x:x, 5)) == [(2,3),(4,1)]
    assert list(c.grouped_chunks("aaabbc", lambda x:x, maximum_items=2)) == [("a",("a","a")),("a",("a",)),("b",("b","b")),("c",("c",))]
    assert list(c.flatten_chunks([(1,2),(),(3,)])) == [1,2,3]
    assert list(c.take_chunks(range(100), 2, 2)) == [(0,1),(2,3)]
    assert list(c.chunk_pairs(range(5),2)) == [(None,(0,1)),((0,1),(2,3)),((2,3),(4,))]
    assert list(c.validate_chunks(range(3),2,lambda b: all(x>=0 for x in b))) == [(0,1),(2,)]
    assert list(c.scan_chunks(range(5),2,lambda state,b:state+sum(b),0)) == [1,6,10]
    assert c.chunk_summary(range(5),2) == {"items":5,"batches":3,"last_batch_size":1}
    assert list(c.checkpointed_map(range(3),2,sum,start=10)) == [(1,12),(2,13)]
    assert c.process_until(range(10),2,lambda b:b[0]<2) == 4
    with pytest.raises(ValueError):
        list(c.weighted_chunks([6],lambda x:x,5))
    with pytest.raises(ValueError):
        list(c.validate_chunks([1],2,lambda b:False))
    with pytest.raises(ValueError):
        list(c.flatten_chunks([(1,2)],maximum_batch_size=1))
    with pytest.raises(ValueError):
        c.process_until(range(10),2,lambda b:True,maximum_batches=1)
