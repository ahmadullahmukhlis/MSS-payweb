import asyncio
import pytest
from pyweb import orm_keyset_batches as keyset

def test_collect_process(monkeypatch):
    async def pages(*args,**kwargs):
        yield {"rows":[1,2],"next_after":2,"exhausted":False}
        yield {"rows":[3],"next_after":3,"exhausted":True}
    monkeypatch.setattr(keyset,"keyset_async_pages",pages)
    monkeypatch.setattr(keyset,"keyset_checkpoint",lambda model,page,**kw:{"after":page["next_after"],"exhausted":page["exhausted"]})
    assert asyncio.run(keyset.keyset_async_collect(None,None))=={"rows":[1,2,3],"checkpoint":{"after":3,"exhausted":True}}
    with pytest.raises(ValueError):asyncio.run(keyset.keyset_async_collect(None,None,maximum=2))
    seen=[]
    async def callback(row):seen.append(row)
    assert asyncio.run(keyset.keyset_async_process(None,None,callback))["processed"]==3
    assert seen==[1,2,3]
