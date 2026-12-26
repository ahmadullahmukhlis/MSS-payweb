import asyncio
import pytest
from pyweb.async_pipeline import AsyncPipeline
from pyweb.async_pipeline_scoped_stream import PipelineOutcome

async def identity(v):return v

def run(fn):asyncio.run(fn())

def test_slow_source_not_blocking():
    async def main():
        next_allowed=asyncio.Event()
        async def source():
            yield 1
            await next_allowed.wait()
            yield 2
        async with AsyncPipeline().stream_scoped(source(),identity,concurrency=2) as rows:
            assert (await asyncio.wait_for(anext(rows),.5)).value==1
            next_allowed.set()
            assert [row.value async for row in rows]==[2]
    run(main)

def test_settled_failure():
    async def main():
        async def fn(v):
            if v==2:raise ValueError("private")
            return v
        async with AsyncPipeline().stream_scoped([1,2,3],fn,settled=True) as rows:
            result={r.index:r async for r in rows}
        assert result[1]==PipelineOutcome(1,False,error_type="ValueError")
        assert result[2].value==3
    run(main)

def test_source_timeout():
    async def main():
        async def source():await asyncio.sleep(10);yield 1
        with pytest.raises(TimeoutError):
            async with AsyncPipeline().stream_scoped(source(),identity,source_timeout=.01) as rows:
                await anext(rows)
    run(main)

def test_task_timeout_settled():
    async def main():
        async def slow(v):await asyncio.sleep(10)
        async with AsyncPipeline().stream_scoped([1],slow,settled=True,timeout=.01) as rows:
            assert (await anext(rows)).error_type=="TimeoutError"
    run(main)

def test_swallowed_timeout():
    async def main():
        async def slow(v):
            try:await asyncio.sleep(10)
            except asyncio.CancelledError:return 1
        async with AsyncPipeline().stream_scoped([1],slow,settled=True,timeout=.01) as rows:
            assert not (await anext(rows)).ok
    run(main)

def test_source_cleanup():
    async def main():
        closed=[]
        async def source():
            try:
                yield 1
                await asyncio.sleep(10)
            finally:closed.append(True)
        async with AsyncPipeline().stream_scoped(source(),identity) as rows:await anext(rows)
        assert closed==[True]
    run(main)

def test_job_cancel_propagates():
    async def main():
        async def stop(v):raise asyncio.CancelledError()
        with pytest.raises(asyncio.CancelledError):
            async with AsyncPipeline().stream_scoped([1],stop,settled=True) as rows:await anext(rows)
    run(main)

def test_input_budget():
    async def main():
        with pytest.raises(ValueError):
            async with AsyncPipeline().stream_scoped([1,2],identity,maximum=1) as rows:
                [r async for r in rows]
    run(main)

def test_empty():
    async def main():
        async with AsyncPipeline().stream_scoped([],identity) as rows:assert [r async for r in rows]==[]
    run(main)

def test_invalid_options():
    async def main():
        with pytest.raises(ValueError):
            async with AsyncPipeline().stream_scoped([],identity,settled=1):pass
    run(main)

def test_source_context_survives_reads_and_close():
    from contextvars import ContextVar
    marker=ContextVar("source-marker",default="outer")
    async def main():
        closed=[]
        async def source():
            token=marker.set("source")
            try:
                yield 1
                assert marker.get()=="source"
                yield 2
            finally:
                marker.reset(token)
                closed.append(True)
        async with AsyncPipeline().stream_scoped(source(),identity) as rows:
            assert sorted(r.value for r in [v async for v in rows])==[1,2]
        assert marker.get()=="outer" and closed==[True]
    run(main)
