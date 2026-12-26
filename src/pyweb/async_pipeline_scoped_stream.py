"""Stream completion-order pipeline results using bounded in-flight tasks."""
import asyncio
from contextlib import asynccontextmanager, nullcontext
from contextvars import copy_context
from dataclasses import dataclass
from math import isfinite

from .async_pipeline import AsyncPipeline
from .container import Container
from .request_context import isolated


@dataclass(frozen=True)
class PipelineResult:
    index: int
    value: object


@dataclass(frozen=True)
class PipelineOutcome:
    index: int
    ok: bool
    value: object = None
    error_type: str | None = None


@asynccontextmanager
async def scoped_stream(pipeline, values, destination, *, concurrency=4,
                        maximum=10000, timeout=None, container=None,
                        settled=False, source_timeout=None):
    """Each job starts with a fresh context. Use 'async with' for early exit.

    Source reads are serialized in tasks sharing a dedicated context; pending reads do not
    block completed jobs. Callbacks must cooperate with cancellation.
    Settled mode reports individual ordinary failures, not cancellation.
    """
    if not isinstance(pipeline,AsyncPipeline) or not callable(destination):
        raise TypeError("Expected pipeline and destination")
    if (type(concurrency) is not int or not 1<=concurrency<=64
            or type(maximum) is not int or not 1<=maximum<=1000000
            or type(settled) is not bool
            or any(v is not None and (type(v) not in (int,float)
                or not isfinite(v) or not 0<v<=300) for v in (timeout,source_timeout))):
        raise ValueError("Invalid pipeline budget")
    if container is not None and not isinstance(container,Container):
        raise TypeError("Expected dependency container")
    asynchronous=hasattr(values,"__aiter__")
    source_context=copy_context()
    source=source_context.run(aiter if asynchronous else iter,values)
    tasks=set()
    reader=None
    source_done=False
    index=0
    end=object()

    async def execute(identity,value):
        try:
            with isolated(), (container.scope() if container is not None else nullcontext()):
                timer=asyncio.timeout(timeout)
                async with timer:result=await pipeline.run(value,destination)
                if timer.expired():raise TimeoutError("Pipeline job deadline exceeded")
        except Exception as exc:
            if not settled:raise
            return PipelineOutcome(identity,False,error_type=type(exc).__name__)
        return PipelineOutcome(identity,True,result) if settled else PipelineResult(identity,result)

    async def read_one():
        timer=asyncio.timeout(source_timeout)
        async with timer:
            value=await anext(source,end) if asynchronous else next(source,end)
        if timer.expired():raise TimeoutError("Pipeline source deadline exceeded")
        return value

    async def results():
        nonlocal reader,source_done,index
        while not source_done or tasks or reader is not None:
            if reader is None and not source_done and len(tasks)<concurrency:
                reader=asyncio.create_task(read_one(),context=source_context)
            waiting=tasks | ({reader} if reader is not None else set())
            if not waiting:return
            done,_=await asyncio.wait(waiting,return_when=asyncio.FIRST_COMPLETED)
            ready=[]
            for task in done & tasks:
                ready.append(task.result())
            tasks.difference_update(done)
            # A completed result is delivered even when an independent source
            # read has stalled; at most one source read is ever pending.
            for result in sorted(ready,key=lambda r:r.index):
                yield result
            if reader in done:
                value=reader.result()
                reader=None
                if value is end:source_done=True
                else:
                    if index>=maximum:raise ValueError("Pipeline input exceeds budget")
                    tasks.add(asyncio.create_task(execute(index,value)))
                    index+=1

    stream=results()
    try:
        yield stream
    finally:
        try:
            await stream.aclose()
        finally:
            outstanding=tasks | ({reader} if reader is not None else set())
            for task in outstanding:task.cancel()
            if outstanding:await asyncio.gather(*outstanding,return_exceptions=True)
            close=getattr(source,"aclose" if asynchronous else "close",None)
            if callable(close):
                if asynchronous:
                    async def close_source():await close()
                    await asyncio.create_task(close_source(),context=source_context)
                else:source_context.run(close)
