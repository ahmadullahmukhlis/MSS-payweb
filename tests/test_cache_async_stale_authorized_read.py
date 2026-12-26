import asyncio
import pytest
from pyweb.cache_async_stale import AsyncStaleCache

def test_authorized_read(monkeypatch):
    cache=object.__new__(AsyncStaleCache)
    calls=[]
    async def get_many(keys,*,allow_stale=False):
        calls.append((keys,allow_stale))
        return {"a":1}
    monkeypatch.setattr(cache,"get_many",get_many)
    async def authorize(actor,key):return actor=="owner" and key=="a"
    with pytest.raises(PermissionError):
        asyncio.run(cache.authorized_read_many(["a","b"],actor="owner",authorize=authorize))
    assert not calls
    assert asyncio.run(cache.authorized_read_many(["a"],actor="owner",authorize=authorize,allow_stale=True))=={"a":1}
    assert calls==[(("a",),True)]
