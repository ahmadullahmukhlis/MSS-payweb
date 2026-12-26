import asyncio
import pytest
from pyweb import orm_keyset_batches as keyset

def test_async_pagination(monkeypatch):
    calls=[]
    async def page(model,session,**options):
        calls.append(options["after"])
        return {"rows":[1],"next_after":1,"exhausted":False} if options["after"] is None else {"rows":[2],"next_after":2,"exhausted":True}
    monkeypatch.setattr(keyset,"keyset_async_page",page)
    async def run():
        return [row async for row in keyset.keyset_async_pages(None,None,size=1)]
    assert len(asyncio.run(run()))==2
    assert calls==[None,1]
