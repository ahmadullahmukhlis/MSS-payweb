import asyncio
import pytest
from pyweb.event_async_dispatch_policy import dispatch_async
def test_dispatch():
    async def double(v): return v*2
    async def bad(v): raise ValueError("bad")
    assert asyncio.run(dispatch_async([],2))==()
    assert asyncio.run(dispatch_async([double,lambda v:v+1],3))==(6,4)
    result=asyncio.run(dispatch_async([bad,double],3))
    assert isinstance(result[0],ValueError)
    assert result[1]==6
    with pytest.raises(ValueError): asyncio.run(dispatch_async([],1,concurrency=0))
