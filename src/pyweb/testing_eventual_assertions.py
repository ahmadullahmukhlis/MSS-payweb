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

def assert_eventually_true(predicate,**options):
    def check():
        value=predicate()
        if value is not True:raise AssertionError("Condition is not true")
        return value
    return eventually(check,**options)

def assert_eventually_equal(read,expected,**options):
    def check():
        value=read()
        if value!=expected:raise AssertionError("Unexpected value")
        return value
    return eventually(check,**options)

def assert_eventually_contains(read,item,**options):
    def check():
        value=read()
        if item not in value:raise AssertionError("Item missing")
        return value
    return eventually(check,**options)

def assert_eventually_count(read,count,**options):
    if type(count) is not int or count<0:raise ValueError("Invalid count")
    return assert_eventually_equal(lambda:len(read()),count,**options)

def assert_eventually_greater(read,minimum,**options):
    def check():
        value=read()
        if not value>minimum:raise AssertionError("Value did not exceed minimum")
        return value
    return eventually(check,**options)

def poll_samples(read,count,*,interval=.05,sleep=time.sleep):
    if type(count) is not int or not 1<=count<=1000 or type(interval) not in (int,float) or not math.isfinite(interval) or not 0<=interval<=10:raise ValueError("Invalid sample configuration")
    result=[]
    for i in range(count):
        if i:sleep(interval)
        result.append(read())
    return tuple(result)

def assert_stable(read,expected,count,**options):
    values=poll_samples(read,count,**options)
    if any(v!=expected for v in values):raise AssertionError("Value changed during samples")
    return values

def assert_monotonic(read,count,*,strict=False,**options):
    if type(strict) is not bool:raise ValueError("Invalid monotonic policy")
    values=poll_samples(read,count,**options)
    if any(not (a<b if strict else a<=b) for a,b in zip(values,values[1:])):raise AssertionError("Samples not monotonic")
    return values

def eventually_all(assertions,**options):
    if not isinstance(assertions,(tuple,list)) or not 1<=len(assertions)<=100 or any(not callable(a) for a in assertions):raise ValueError("Invalid assertions")
    return eventually(lambda:tuple(a() for a in assertions),**options)

async def assert_eventually_true_async(predicate,**options):
    async def check():
        value=await predicate()
        if value is not True:raise AssertionError("Condition is not true")
        return value
    return await eventually_async(check,**options)
