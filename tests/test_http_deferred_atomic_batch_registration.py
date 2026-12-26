import asyncio
import pytest
from pyweb.http_deferred_callbacks import DeferredQueue

def test_batch_registration():
    calls=[]
    async def a():calls.append("a")
    async def b():calls.append("b")
    queue=DeferredQueue(maximum=2)
    queue.add("a",a)
    with pytest.raises(ValueError):queue.add_many({"b":(b,1),"a":(a,1)})
    assert queue.pending()==("a",)
    with pytest.raises(ValueError):queue.add_many({"b":(b,0)})
    assert queue.pending()==("a",)
    assert queue.add_many({"b":(b,1)})==("b",)
    assert [r.status for r in asyncio.run(queue.run())]==["completed","completed"]
    assert calls==["a","b"]
    with pytest.raises(RuntimeError):queue.add_many({"a":(a,1)})
