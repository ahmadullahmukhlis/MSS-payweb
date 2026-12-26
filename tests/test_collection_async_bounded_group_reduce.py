import asyncio
import pytest
from pyweb.collection_async import collect_async

def test_group_reduce():
    async def key(item):return item%2
    async def append(acc,item):
        acc.append(item)
        return acc
    initial=[]
    result=asyncio.run(collect_async(range(6)).reduce_by(key,append,initial))
    assert result=={0:[0,2,4],1:[1,3,5]}
    assert initial==[]
    with pytest.raises(ValueError):
        asyncio.run(collect_async(range(6)).reduce_by(key,append,initial,maximum_groups=1))
    with pytest.raises(ValueError):
        asyncio.run(collect_async(range(6)).reduce_by(key,append,initial,maximum=2))
