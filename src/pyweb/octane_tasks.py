"""Cooperative asynchronous task deadlines atop the framework concurrency contract."""
import asyncio,math
from contextvars import Context
from .concurrency import _tasks,TaskFailures
async def concurrent(tasks,*,workers=4,timeout=10):
    items=_tasks(tasks,workers)
    if type(timeout) not in (int,float) or not math.isfinite(timeout) or not .01<=timeout<=120:raise ValueError("Invalid task timeout")
    semaphore=asyncio.Semaphore(workers)
    results={};errors={}
    async def invoke(name,fn):
        async with semaphore:
            try:results[name]=await fn()
            except Exception as exc:errors[name]=exc
    jobs={}
    try:
        async with asyncio.timeout(timeout):
            async with asyncio.TaskGroup() as group:
                for name,fn in items:jobs[name]=group.create_task(invoke(name,fn),context=Context())
    except TimeoutError:
        for name in jobs:
            if name not in results and name not in errors:errors[name]=TimeoutError("Task deadline exceeded")
    for name,job in jobs.items():
        if job.cancelled() and name not in results and name not in errors:errors[name]=asyncio.CancelledError()
    ordered={name:results[name] for name,_ in items if name in results}
    if errors:raise TaskFailures({name:errors[name] for name,_ in items if name in errors},ordered)
    return ordered
