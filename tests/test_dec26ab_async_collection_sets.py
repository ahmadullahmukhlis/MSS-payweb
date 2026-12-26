import asyncio
import pytest
from pyweb.collection_async import collect_async

def run(coro):return asyncio.run(coro)
async def collect(rows):return list(await rows.collect())

def test_intersection():assert run(collect(collect_async([3,2,2,1]).intersection([2,3])))==[3,2]
def test_difference():assert run(collect(collect_async([3,2,2,1]).difference([3])))==[2,1]
def test_union():
    assert run(collect(collect_async([3,2,2]).union([2,1])))==[3,2,1]
    with pytest.raises(ValueError):run(collect(collect_async([1,2]).union([3],maximum=2)))
def test_symmetric_difference():assert run(collect(collect_async([3,2,2]).symmetric_difference([2,1])))==[3,1]
def test_merge():
    assert run(collect(collect_async([1,3,5]).merge_sorted([2,3,4])))==[1,2,3,3,4,5]
    assert run(collect(collect_async([5,3]).merge_sorted([4,2],descending=True)))==[5,4,3,2]
    with pytest.raises(ValueError):run(collect(collect_async([2,1]).merge_sorted([3])))
def test_chunk_by():
    assert run(collect(collect_async([1,3,2,4,5]).chunk_by(lambda x:x%2)))==[(1,(1,3)),(0,(2,4)),(1,(5,))]
    with pytest.raises(ValueError):run(collect(collect_async([1,3]).chunk_by(lambda x:x%2,maximum_chunk=1)))
def test_map_with_keys():
    assert run(collect_async([1,2]).map_with_keys(lambda x:(str(x),x*2)))=={"1":2,"2":4}
    with pytest.raises(ValueError):run(collect_async([1,1]).map_with_keys(lambda x:(x,x)))
def test_map_to_groups():
    async def key(x):return x%2,x*2
    assert run(collect_async([1,2,3]).map_to_groups(key))=={1:[2,6],0:[4]}
def test_partition_map():
    assert run(collect_async([1,2,3]).partition_map(lambda x:(x%2==0,str(x))))==(["2"],["1","3"])
def test_reduce_while():
    async def main():
        closed=[]
        async def source():
            try:
                for i in range(100):yield i
            finally:closed.append(True)
        assert await collect_async(source()).reduce_while(lambda a,v:(v<3,a+v),0)==6
        assert closed==[True]
    run(main())
