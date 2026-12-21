import pytest
from pyweb import batch_chunks as b

def test_index(): assert list(b.indexed_chunks(range(3),2,start=5)) == [(5,(0,1)),(6,(2,))]
def test_offset(): assert list(b.chunk_offsets(range(3),2,start=7)) == [(7,(0,1)),(9,(2,))]
def test_padded(): assert list(b.padded_chunks([1],2,fill=0)) == [(1,0)]
def test_map(): assert list(b.map_chunks(range(4),2,sum)) == [1,5]
def test_filter(): assert list(b.filter_chunks(range(3),2,lambda x:len(x)==2)) == [(0,1)]
def test_reduce(): assert b.reduce_chunks(range(4),2,lambda a,x:a+sum(x),0) == 6
def test_resume(): assert list(b.resume_chunks(range(5),2,3)) == [(3,(3,4))]
def test_bound():
    assert list(b.bounded_chunks(range(2),1,2)) == [(0,),(1,)]
    with pytest.raises(ValueError): list(b.bounded_chunks(range(3),2,2))
def test_partition(): assert list(b.partition_chunks(range(3),3,lambda x:x%2==0)) == [((0,2),(1,))]
def test_checkpoint(): assert list(b.chunk_checkpoints(range(3),2)) == [((0,1),2),((2,),3)]
