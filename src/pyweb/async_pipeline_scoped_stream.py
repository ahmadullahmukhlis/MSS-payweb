"""Stream completion-order pipeline results using bounded in-flight tasks."""
import asyncio
from contextlib import asynccontextmanager, nullcontext
from dataclasses import dataclass
from math import isfinite

from .async_pipeline import AsyncPipeline
from .container import Container
from .request_context import isolated


@dataclass(frozen=True)
class PipelineResult:
    index: int
    value: object


@asynccontextmanager
async def scoped_stream(pipeline, values, destination, *, concurrency=4,
                        maximum=10000, timeout=None, container=None):
    """Each job starts with a fresh context. Use 'async with' for early exit.

    Callbacks must cooperate with cancellation. Synchronous work cannot be
    interrupted by an asyncio deadline. Inputs are trusted application objects.
    """
    if not isinstance(pipeline,AsyncPipeline) or not callable(destination):
        raise TypeError("Expected pipeline and destination")
    if (type(concurrency) is not int or not 1<=concurrency<=64
            or type(maximum) is not int or not 1<=maximum<=1000000
            or timeout is not None and (type(timeout) not in (int,float)
                or not isfinite(timeout) or not 0<timeout<=300)):
        raise ValueError("Invalid pipeline budget")
    if container is not None and not isinstance(container,Container):
        raise TypeError("Expected dependency container")
    asynchronous=hasattr(values,"__aiter__")
    source=aiter(values) if asynchronous else iter(values)
    tasks=set()
    source_done=False
    index=0

    async def execute(identity,value):
        with isolated(), (container.scope() if container is not None else nullcontext()):
            async with asyncio.timeout(timeout):
                return PipelineResult(identity,await pipeline.run(value,destination))

    async def read_one():
        nonlocal index,source_done
        try:
            value=await anext(source) if asynchronous else next(source)
        except (StopAsyncIteration,StopIteration):
            source_done=True
            return
        if index>=maximum:
            raise ValueError("Pipeline input exceeds budget")
        tasks.add(asyncio.create_task(execute(index,value)))
        index+=1

    async def results():
        # Fill only up to the concurrency budget; never pre-materialize input.
        while not source_done and len(tasks)<concurrency:
            await read_one()
        while tasks:
            done,_=await asyncio.wait(tasks,return_when=asyncio.FIRST_COMPLETED)
            # Retrieve every finished task, including exceptions, before
            # removing tasks from the cleanup set.
            ready=[]
            for task in done:
                ready.append(task.result())
            tasks.difference_update(done)
            for result in sorted(ready,key=lambda r:r.index):
                yield result
                if not source_done:
                    await read_one()

    stream=results()
    try:
        yield stream
    finally:
        try:
            await stream.aclose()
        finally:
            for task in tasks:
                task.cancel()
            if tasks:
                await asyncio.gather(*tasks,return_exceptions=True)
            close=getattr(source,"aclose" if asynchronous else "close",None)
            if callable(close):
                if asynchronous:
                    await close()
                else:
                    close()
