import asyncio
import pytest
from sqlalchemy.ext.asyncio import AsyncSession
from pyweb import orm_keyset_batches as keyset

def test_resume_bridge(monkeypatch):
    calls=[]
    class Session(AsyncSession):
        async def run_sync(self,fn):return fn("sync")
    def resume(model,session,checkpoint,**options):
        calls.append((model,session,checkpoint,options))
        return {"rows":[]}
    monkeypatch.setattr(keyset,"keyset_resume",resume)
    assert asyncio.run(keyset.keyset_async_resume("model",Session(),{"cursor":1},size=2))=={"rows":[]}
    assert calls==[("model","sync",{"cursor":1},{"size":2,"predicates":()})]
    with pytest.raises(TypeError):asyncio.run(keyset.keyset_async_resume(None,None,{}))
