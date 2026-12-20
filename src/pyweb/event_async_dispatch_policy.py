import asyncio
import inspect

async def dispatch_async(listeners, payload, *, concurrency=4):
    if type(concurrency) is not int or not 1<=concurrency<=100: raise ValueError("Invalid concurrency")
    listeners=tuple(listeners)
    if any(not callable(fn) for fn in listeners): raise TypeError("Expected listeners")
    semaphore=asyncio.Semaphore(concurrency)
    async def invoke(fn):
        async with semaphore:
            result=fn(payload)
            return await result if inspect.isawaitable(result) else result
    return tuple(await asyncio.gather(*(invoke(fn) for fn in listeners),return_exceptions=True))
