import asyncio
import pytest
from pyweb import orm_query_savepoint as module

def test_preflight(monkeypatch):
    calls=[]
    async def execute(s,rows,**options):
        calls.extend(key for key,fn in rows)
        return {"done":True}
    monkeypatch.setattr(module,"savepoint_async_batch",execute)
    async def allow(actor,key):return key=="a"
    operations=[("a",lambda s:1),("b",lambda s:2)]
    with pytest.raises(PermissionError):
        asyncio.run(module.savepoint_async_authorized_batch(None,operations,actor="owner",authorize=allow))
    assert not calls
    assert asyncio.run(module.savepoint_async_authorized_batch(None,operations,actor="owner",authorize=lambda *a:True))=={"done":True}
    assert calls==["a","b"]
