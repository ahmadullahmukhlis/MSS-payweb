import asyncio
from concurrent.futures import ThreadPoolExecutor
import pytest
from pyweb.queue_handler_middleware_pipeline import JobPipeline,AsyncJobPipeline

def test_thread_owned_continuation_and_derivation():
    calls=[]
    def handler(value):calls.append(value);return value
    def middleware(value,proceed):
        with ThreadPoolExecutor(max_workers=1) as pool:
            with pytest.raises(RuntimeError):pool.submit(proceed,999).result()
        return proceed(value)
    pipeline=JobPipeline(handler).owned().append(middleware)
    assert pipeline(1)==1 and calls==[1]
    assert pipeline.without(middleware).thread_bound
    assert pipeline.with_handler(handler).thread_bound
    assert pipeline.strict().thread_bound

def test_task_owned_continuation():
    async def run():
        calls=[]
        async def handler(value):calls.append(value);return value
        async def middleware(value,proceed):
            with pytest.raises(RuntimeError):await asyncio.create_task(proceed(999))
            return await proceed(value)
        pipeline=AsyncJobPipeline(handler).owned().append(middleware)
        assert await pipeline.execute(1)==1 and calls==[1]
        assert pipeline.prepend(middleware).task_bound
    asyncio.run(run())

def test_sync_execution_snapshots_handler_and_middleware():
    def step(value,proceed):
        pipeline.handler=lambda v:999
        pipeline.middleware=()
        return proceed(value)
    pipeline=JobPipeline(lambda v:v+1,[step]).owned()
    assert pipeline(1)==2
    assert pipeline(1)==999

def test_async_execution_snapshots_handler_and_middleware():
    async def run():
        async def step(value,proceed):
            pipeline.handler=lambda v:999
            pipeline.middleware=()
            return await proceed(value)
        pipeline=AsyncJobPipeline(lambda v:v+1,[step]).owned()
        assert await pipeline.execute(1)==2
        assert await pipeline.execute(1)==999
    asyncio.run(run())
