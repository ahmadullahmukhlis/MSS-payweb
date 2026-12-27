import asyncio
import pytest
from pyweb.http_deferred_callbacks import DeferredQueue, DeferredMiddleware, defer


async def noop():
    pass


def test_unsuccessful_queue():
    async def run():
        q=DeferredQueue()
        q.add("normal",noop)
        q.add("always",noop,always=True)
        rows=await q.run(successful=False)
        assert [r.status for r in rows]==["skipped","completed"]
    asyncio.run(run())


def test_invalid_policy():
    q=DeferredQueue()
    with pytest.raises(ValueError):
        q.add("bad",noop,always=1)


def test_replace_preserves_policy():
    async def run():
        q=DeferredQueue()
        q.add("a",noop,always=True)
        q.replace("a",noop)
        assert (await q.run(successful=False))[0].status=="completed"
    asyncio.run(run())


@pytest.mark.parametrize("status,complete,expected",[(500,True,["always"]),(200,True,["normal","always"]),(500,False,[])])
def test_response_policy(status,complete,expected):
    async def run():
        seen=[]
        async def normal():
            seen.append("normal")
        async def always():
            seen.append("always")
        async def app(scope,receive,send):
            defer("normal",normal)
            defer("always",always,always=True)
            await send({"type":"http.response.start","status":status,"headers":[]})
            await send({"type":"http.response.body","body":b"", "more_body":not complete})
        async def send(message):
            pass
        await DeferredMiddleware(app)({"type":"http"},None,send)
        assert seen==expected
    asyncio.run(run())


def test_batch_default_policy():
    async def run():
        q=DeferredQueue()
        q.add_many({"a":(noop,1)})
        assert (await q.run(successful=False))[0].status=="skipped"
    asyncio.run(run())
