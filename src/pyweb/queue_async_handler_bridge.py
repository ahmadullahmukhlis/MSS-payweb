import asyncio
import inspect
import math
from functools import wraps

def handler_timeout(seconds):
    if type(seconds) not in (int,float) or not math.isfinite(seconds) or not 0<seconds<=86400:raise ValueError("Invalid handler timeout")
    return float(seconds)

def heartbeat_interval(seconds,lease_seconds):
    if type(lease_seconds) is not int or lease_seconds<1 or type(seconds) not in (int,float) or not math.isfinite(seconds) or not 0<seconds<lease_seconds/2:raise ValueError("Invalid heartbeat interval")
    return float(seconds)

async def invoke_async(handler,*args,timeout=30):
    timeout=handler_timeout(timeout)
    if not callable(handler):raise TypeError('Expected handler')
    timer=asyncio.timeout(timeout)
    async with timer:
        result=handler(*args)
        if not inspect.isawaitable(result):raise TypeError("Expected async handler")
        value=await result
    if timer.expired():raise TimeoutError('Handler deadline exceeded')
    return value

def run_async_handler(handler,*args,timeout=30):
    try:asyncio.get_running_loop()
    except RuntimeError:pass
    else:raise RuntimeError("Queue bridge requires a synchronous worker thread")
    return asyncio.run(invoke_async(handler,*args,timeout=timeout))

async def renew_until_done(context,interval,stop):
    while not stop.is_set():
        try:await asyncio.wait_for(stop.wait(),interval)
        except TimeoutError:
            if await asyncio.to_thread(context.heartbeat) is not True:raise RuntimeError("Job lease lost")

async def invoke_with_lease(handler,payload,context,*,timeout,interval):
    handler_timeout(timeout)
    if type(interval) not in (int,float) or not math.isfinite(interval) or not 0<interval<=86400:
        raise ValueError('Invalid heartbeat interval')
    if not callable(getattr(context,'heartbeat',None)):raise TypeError('Heartbeat required')
    stop=asyncio.Event()
    async def work():
        try:return await invoke_async(handler,payload,context,timeout=timeout)
        finally:stop.set()
    async with asyncio.TaskGroup() as tasks:
        result=tasks.create_task(work())
        tasks.create_task(renew_until_done(context,interval,stop))
    return result.result()

def async_handler(handler,*,timeout=30):
    handler_timeout(timeout)
    if not inspect.iscoroutinefunction(handler):raise TypeError("Async function required")
    @wraps(handler)
    def wrapped(payload):return run_async_handler(handler,payload,timeout=timeout)
    return wrapped

def leased_async_handler(handler,*,timeout,interval,lease_seconds):
    timeout=handler_timeout(timeout);interval=heartbeat_interval(interval,lease_seconds)
    handler_timeout(timeout+interval)
    if not inspect.iscoroutinefunction(handler):raise TypeError("Async function required")
    async def work(payload,context):
        return await invoke_with_lease(handler,payload,context,timeout=timeout,interval=interval)
    @wraps(handler)
    def wrapped(payload,context):return run_async_handler(work,payload,context,timeout=timeout+interval)
    return wrapped

def register_async_handler(queue,name,handler,*,timeout=30):
    queue.register(name,async_handler(handler,timeout=timeout))
    return queue

def register_leased_async_handler(queue,name,handler,*,timeout=30,interval=5):
    queue.register(name,leased_async_handler(handler,timeout=timeout,interval=interval,lease_seconds=queue.lease_seconds),with_context=True)
    return queue
