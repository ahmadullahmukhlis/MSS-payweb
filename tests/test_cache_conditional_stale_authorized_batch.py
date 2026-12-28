import asyncio
import pytest
from pyweb.cache_async_conditional_stale import ConditionalStaleCache

def test_full_preflight(monkeypatch):
    cache=object.__new__(ConditionalStaleCache)
    calls=[]
    async def refresh(key,loader,**options):
        calls.append(key)
        return {"value":loader()}
    monkeypatch.setattr(cache,"conditional_refresh",refresh)
    rows={"a":lambda:1,"b":lambda:2}
    with pytest.raises(PermissionError):
        asyncio.run(cache.refresh_many_authorized(rows,actor="owner",authorize=lambda a,k:k=="a"))
    assert not calls
    result=asyncio.run(cache.refresh_many_authorized(rows,actor="owner",authorize=lambda a,k:True,concurrency=1))
    assert result=={"a":{"value":1},"b":{"value":2}}
    assert calls==["a","b"]


def test_async_authorization_preflight(monkeypatch):
    cache=object.__new__(ConditionalStaleCache)
    calls=[]
    async def refresh(key,loader,**options):
        calls.append(key)
        return {"value":loader()}
    async def allow(actor,key):
        return key=="a"
    monkeypatch.setattr(cache,"conditional_refresh",refresh)
    rows={"a":lambda:1,"b":lambda:2}
    with pytest.raises(PermissionError):
        asyncio.run(cache.refresh_many_authorized(rows,actor="owner",authorize=allow))
    assert calls==[]
    with pytest.raises(PermissionError):
        asyncio.run(cache.refresh_many_authorized(rows,actor="owner",authorize=lambda *_:1))
    assert calls==[]
