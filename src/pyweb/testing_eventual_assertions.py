import asyncio
import time
import math

def eventually(assertion,*,timeout=2,interval=.05,clock=time.monotonic,sleep=time.sleep):
    if not math.isfinite(timeout) or not math.isfinite(interval) or not 0<=timeout<=120 or not 0<interval<=10:
        raise ValueError("Invalid polling configuration")
    deadline=clock()+timeout
    while True:
        try:return assertion()
        except AssertionError:
            remaining=deadline-clock()
            if remaining<=0:raise
            sleep(min(interval,remaining))


async def eventually_async(assertion, *, timeout=2, interval=.05):
    """Retry an awaitable assertion, enforcing an overall async deadline.

    Only AssertionError is retried. Cancellation and other failures propagate.
    """
    if (type(timeout) not in (int, float) or type(interval) not in (int, float)
            or not math.isfinite(timeout) or not math.isfinite(interval)
            or not 0 < timeout <= 120 or not 0 < interval <= 10):
        raise ValueError("Invalid polling configuration")
    loop = asyncio.get_running_loop()
    deadline = loop.time() + timeout
    last_error = None
    try:
        async with asyncio.timeout_at(deadline):
            while True:
                try:
                    return await assertion()
                except AssertionError as exc:
                    last_error = exc
                    remaining = deadline - loop.time()
                    if remaining <= 0:
                        raise
                    await asyncio.sleep(min(interval, remaining))
    except TimeoutError:
        if last_error is not None and loop.time() >= deadline:
            raise last_error from None
        raise
