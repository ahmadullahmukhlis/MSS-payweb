import asyncio
from contextlib import asynccontextmanager
import pytest
from pyweb.octane_resources import ResourceMiddleware,resource
def test_isolation_and_cleanup_on_exception():
    async def run():
        opened=[];closed=[];tasks=[]
        @asynccontextmanager
        async def factory():
            item=object();opened.append(item)
            try:yield item
            finally:closed.append(item)
        event=asyncio.Event()
        async def detached():
            await event.wait()
            with pytest.raises(RuntimeError):resource("db")
        async def app(scope,receive,send):
            item=resource("db");await asyncio.sleep(0)
            assert resource("db") is item
            tasks.append(asyncio.create_task(detached()))
            if scope["fail"]:raise ValueError("original")
        middleware=ResourceMiddleware(app,factories={"db":factory})
        results=await asyncio.gather(middleware({"type":"http","fail":False},None,None),middleware({"type":"http","fail":True},None,None),return_exceptions=True)
        assert isinstance(results[1],ValueError)
        event.set();await asyncio.gather(*tasks)
        assert len(opened)==2 and set(opened)==set(closed)
        with pytest.raises(RuntimeError):resource("db")
    asyncio.run(run())
