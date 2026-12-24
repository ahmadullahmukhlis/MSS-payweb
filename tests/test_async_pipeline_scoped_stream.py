import asyncio
import pytest
from pyweb.async_pipeline import AsyncPipeline
from pyweb.async_pipeline_scoped_stream import scoped_stream
from pyweb.container import Container
from pyweb import request_context


def test_scopes_and_concurrency():
    async def run():
        container=Container()
        container.bind("state",lambda _:[],scoped=True)
        peak=active=0
        async def destination(value):
            nonlocal peak,active
            assert request_context.snapshot()=={}
            state=container.resolve("state")
            assert state==[]
            state.append(value)
            request_context.set_value("item",value)
            active+=1
            peak=max(peak,active)
            try:
                await asyncio.sleep(.01)
                assert container.resolve("state")==[value]
                assert request_context.get("item")==value
                return value*2
            finally:
                active-=1
        with request_context.isolated(request_id="outer"),container.scope():
            async with scoped_stream(AsyncPipeline(),range(10),destination,
                                     concurrency=3,container=container) as rows:
                values=[(r.index,r.value) async for r in rows]
            assert container.resolve("state")==[]
            assert request_context.get("request_id")=="outer"
        assert sorted(values)==[(i,i*2) for i in range(10)]
        assert peak==3
    asyncio.run(run())


def test_early_exit_closes_source_and_workers():
    async def run():
        closed=[]
        async def source():
            try:
                for i in range(20):
                    yield i
            finally:
                closed.append(True)
        async def destination(i):
            if i:
                await asyncio.sleep(10)
            return i
        async with scoped_stream(AsyncPipeline(),source(),destination,concurrency=3) as rows:
            assert (await anext(rows)).index==0
        assert closed==[True]
    asyncio.run(run())


def test_timeout_and_input_limit():
    async def run():
        with pytest.raises(TimeoutError):
            async with scoped_stream(AsyncPipeline(),[1],lambda x:asyncio.sleep(1),
                                     timeout=.01) as rows:
                await anext(rows)
        with pytest.raises(ValueError):
            async with scoped_stream(AsyncPipeline(),range(5),lambda x:x,
                                     maximum=2,concurrency=1) as rows:
                [r async for r in rows]
    asyncio.run(run())


def test_pipeline_integration():
    async def run():
        async with AsyncPipeline().stream_scoped([1,2],lambda x:x*2) as rows:
            assert sorted([r.value async for r in rows])==[2,4]
    asyncio.run(run())
