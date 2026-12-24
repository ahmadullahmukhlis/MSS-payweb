import asyncio
import time
import math
from .orm_tools import sync_call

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
        try:return sync_call(assertion)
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
    timer=asyncio.timeout_at(deadline)
    try:
        async with timer:
            while True:
                try:
                    value=await assertion()
                    break
                except AssertionError as exc:
                    last_error=exc
                    remaining=deadline-loop.time()
                    if remaining<=0:raise
                    await asyncio.sleep(min(interval,remaining))
    except TimeoutError:
        if timer.expired() and last_error is not None:raise last_error from None
        raise
    if timer.expired():
        if last_error is not None:raise last_error from None
        raise TimeoutError("Assertion deadline exceeded")
    return value

def assert_eventually_true(predicate,**options):
    def check():
        value=sync_call(predicate)
        if value is not True:raise AssertionError("Condition is not true")
        return value
    return eventually(check,**options)

def assert_eventually_equal(read,expected,**options):
    def check():
        value=sync_call(read)
        if value!=expected:raise AssertionError("Unexpected value")
        return value
    return eventually(check,**options)

def assert_eventually_contains(read,item,**options):
    def check():
        value=sync_call(read)
        if item not in value:raise AssertionError("Item missing")
        return value
    return eventually(check,**options)

def assert_eventually_count(read,count,**options):
    if type(count) is not int or count<0:raise ValueError("Invalid count")
    return assert_eventually_equal(lambda:len(sync_call(read)),count,**options)

def assert_eventually_greater(read,minimum,**options):
    def check():
        value=sync_call(read)
        if not value>minimum:raise AssertionError("Value did not exceed minimum")
        return value
    return eventually(check,**options)

def poll_samples(read,count,*,interval=.05,sleep=time.sleep):
    if type(count) is not int or not 1<=count<=1000 or type(interval) not in (int,float) or not math.isfinite(interval) or not 0<=interval<=10:raise ValueError("Invalid sample configuration")
    result=[]
    for i in range(count):
        if i:sleep(interval)
        result.append(sync_call(read))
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
    return eventually(lambda:tuple(sync_call(a) for a in assertions),**options)

async def assert_eventually_true_async(predicate,**options):
    async def check():
        value=await predicate()
        if value is not True:raise AssertionError("Condition is not true")
        return value
    return await eventually_async(check,**options)


async def assert_eventually_equal_async(read,expected,**options):
    async def check():
        value=await read()
        if value!=expected: raise AssertionError('Unexpected value')
        return value
    return await eventually_async(check,**options)


async def assert_eventually_contains_async(read,item,**options):
    async def check():
        v=await read()
        if item not in v: raise AssertionError('Item absent')
        return v
    return await eventually_async(check,**options)


async def assert_eventually_count_async(read,count,**options):
    if type(count) is not int or count<0: raise ValueError('Invalid count')
    async def size(): return len(await read())
    return await assert_eventually_equal_async(size,count,**options)


async def assert_eventually_greater_async(read,minimum,**options):
    async def check():
        v=await read()
        if not v>minimum: raise AssertionError('Value below threshold')
        return v
    return await eventually_async(check,**options)


async def eventually_all_async(assertions,**options):
    if not isinstance(assertions,(tuple,list)) or not 1<=len(assertions)<=100 or any(not callable(a) for a in assertions): raise ValueError('Invalid assertions')
    async def check(): return tuple([await a() for a in assertions])
    return await eventually_async(check,**options)


async def poll_samples_async(read,count,*,interval=.05):
    if not callable(read) or type(count) is not int or not 1<=count<=1000 or type(interval) not in (int,float) or not math.isfinite(interval) or not 0<=interval<=10: raise ValueError('Invalid sampling policy')
    rows=[]
    for i in range(count):
        if i: await asyncio.sleep(interval)
        rows.append(await read())
    return tuple(rows)


async def assert_stable_async(read,expected,count,**options):
    rows=await poll_samples_async(read,count,**options)
    if any(v!=expected for v in rows): raise AssertionError('Value changed')
    return rows


async def assert_monotonic_async(read,count,*,strict=False,**options):
    if type(strict) is not bool: raise ValueError('Invalid monotonic policy')
    rows=await poll_samples_async(read,count,**options)
    if any(not (a<b if strict else a<=b) for a,b in zip(rows,rows[1:])): raise AssertionError('Samples not monotonic')
    return rows


async def assert_eventually_missing_async(read,item,**options):
    async def check():
        rows=await read()
        if item in rows: raise AssertionError('Unexpected item')
        return rows
    return await eventually_async(check,**options)


async def assert_eventually_predicate_async(read,predicate,**options):
    if not callable(read) or not callable(predicate): raise TypeError('Expected callbacks')
    from .orm_tools import sync_call
    async def check():
        v=await read()
        if sync_call(predicate,v) is not True: raise AssertionError('Predicate failed')
        return v
    return await eventually_async(check,**options)

def assert_eventually_false(predicate,**options):
    def check():
        value=sync_call(predicate)
        if value is not False: raise AssertionError('Condition is not false')
        return value
    return eventually(check,**options)

def assert_eventually_missing(read,item,**options):
    def check():
        value=sync_call(read)
        if item in value: raise AssertionError('Unexpected item')
        return value
    return eventually(check,**options)

def assert_eventually_predicate(read,predicate,**options):
    if not callable(predicate): raise TypeError('Expected predicate')
    def check():
        value=sync_call(read)
        if sync_call(predicate,value) is not True: raise AssertionError('Predicate failed')
        return value
    return eventually(check,**options)

def assert_eventually_less(read,maximum,**options):
    return assert_eventually_predicate(read,lambda v:v<maximum,**options)

def assert_eventually_between(read,minimum,maximum,**options):
    if minimum>maximum: raise ValueError('Reversed interval')
    return assert_eventually_predicate(read,lambda v:minimum<=v<=maximum,**options)

def assert_eventually_not_equal(read,expected,**options):
    return assert_eventually_predicate(read,lambda v:v!=expected,**options)

def assert_eventually_nonempty(read,**options):
    return assert_eventually_predicate(read,lambda v:len(v)>0,**options)

def assert_eventually_empty(read,**options):
    return assert_eventually_predicate(read,lambda v:len(v)==0,**options)

def assert_eventually_type(read,expected,**options):
    if not isinstance(expected,type): raise TypeError('Expected type')
    return assert_eventually_predicate(read,lambda v:type(v) is expected,**options)

def assert_eventually_keys(read,keys,**options):
    from collections.abc import Mapping
    if not isinstance(keys,(tuple,list)) or len(keys)>1000 or any(not isinstance(k,str) for k in keys): raise ValueError('Invalid key selection')
    return assert_eventually_predicate(read,lambda v:isinstance(v,Mapping) and set(keys)<=v.keys(),**options)


async def assert_eventually_false_async(read,**options):
    return await assert_eventually_predicate_async(read,lambda v:v is False,**options)


async def assert_eventually_less_async(read,maximum,**options):
    return await assert_eventually_predicate_async(read,lambda v:v<maximum,**options)


async def assert_eventually_between_async(read,minimum,maximum,**options):
    if minimum>maximum:raise ValueError("Reversed interval")
    return await assert_eventually_predicate_async(read,lambda v:minimum<=v<=maximum,**options)


async def assert_eventually_not_equal_async(read,expected,**options):
    return await assert_eventually_predicate_async(read,lambda v:v!=expected,**options)


async def assert_eventually_nonempty_async(read,**options):
    return await assert_eventually_predicate_async(read,lambda v:len(v)>0,**options)


async def assert_eventually_empty_async(read,**options):
    return await assert_eventually_predicate_async(read,lambda v:len(v)==0,**options)


async def assert_eventually_type_async(read,expected,**options):
    if not isinstance(expected,type):raise TypeError("Expected type")
    return await assert_eventually_predicate_async(read,lambda v:type(v) is expected,**options)


async def assert_eventually_keys_async(read,keys,**options):
    from collections.abc import Mapping
    if not isinstance(keys,(list,tuple)) or len(keys)>1000 or any(not isinstance(k,str) for k in keys):
        raise ValueError("Invalid key selection")
    required=frozenset(keys)
    return await assert_eventually_predicate_async(read,lambda v:isinstance(v,Mapping) and required<=v.keys(),**options)


async def assert_eventually_exact_keys_async(read,keys,**options):
    from collections.abc import Mapping
    if not isinstance(keys,(list,tuple)) or len(keys)>1000 or any(not isinstance(k,str) for k in keys):
        raise ValueError("Invalid key selection")
    required=frozenset(keys)
    return await assert_eventually_predicate_async(read,lambda v:isinstance(v,Mapping) and required==v.keys(),**options)


async def assert_eventually_subset_async(read,expected,**options):
    from collections.abc import Mapping
    from copy import deepcopy
    if not isinstance(expected,Mapping) or len(expected)>1000:raise ValueError("Invalid expected mapping")
    expected=deepcopy(dict(expected))
    return await assert_eventually_predicate_async(read,lambda v:isinstance(v,Mapping) and all(k in v and v[k]==x for k,x in expected.items()),**options)
