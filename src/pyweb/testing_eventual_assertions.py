import asyncio
import time
import math

def eventually(assertion,*,timeout=2,interval=.05,clock=time.monotonic,sleep=time.sleep):
    if any(type(v) not in (int,float) or not math.isfinite(v) for v in (timeout,interval)) or not 0<=timeout<=120 or not 0<interval<=10 or not all(callable(v) for v in (assertion,clock,sleep)):
        raise ValueError("Invalid polling configuration")
    if timeout and interval<.000001:raise ValueError("Polling interval too small")
    start=clock()
    if type(start) not in (int,float) or not math.isfinite(start):raise ValueError("Invalid clock")
    deadline=start+timeout
    previous=start
    maximum=min(100000,math.ceil(timeout/interval)+1) if timeout else 1
    for attempt in range(maximum):
        try:return assertion()
        except AssertionError:
            if attempt+1==maximum:raise
            now=clock()
            if type(now) not in (int,float) or not math.isfinite(now) or now<previous:raise ValueError("Invalid clock") from None
            previous=now
            remaining=deadline-now
            if remaining<=0:raise
            sleep(min(interval,remaining))

async def eventually_async(assertion, *, timeout=2, interval=.05):
    """Retry an awaitable assertion under an overall async deadline."""
    if (type(timeout) not in (int,float) or type(interval) not in (int,float)
            or not math.isfinite(timeout) or not math.isfinite(interval)
            or not 0<timeout<=120 or not 0<interval<=10):
        raise ValueError("Invalid polling configuration")
    loop=asyncio.get_running_loop()
    deadline=loop.time()+timeout
    last_error=None
    try:
        async with asyncio.timeout_at(deadline):
            while True:
                try:return await assertion()
                except AssertionError as exc:
                    last_error=exc
                    remaining=deadline-loop.time()
                    if remaining<=0:raise
                    await asyncio.sleep(min(interval,remaining))
    except TimeoutError:
        if last_error is not None and loop.time()>=deadline:raise last_error from None
        raise
