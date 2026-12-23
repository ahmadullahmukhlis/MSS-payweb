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

def task_names(tasks,*,workers=4):
    return tuple(name for name,_ in _tasks(tasks,workers))

def task_subset(tasks,names,*,workers=4):
    entries=dict(_tasks(tasks,workers))
    if not isinstance(names,(list,tuple)) or not names or len(set(names))!=len(names) or not set(names)<=entries.keys():raise ValueError('Invalid task selection')
    return {name:entries[name] for name in names}

def task_batches(tasks,*,size=4,workers=4):
    items=tuple(_tasks(tasks,workers))
    if type(size) is not int or not 1<=size<=100:raise ValueError('Invalid batch size')
    return tuple(dict(items[i:i+size]) for i in range(0,len(items),size))

async def concurrent_report(tasks,*,workers=4,timeout=10):
    try:results=await concurrent(tasks,workers=workers,timeout=timeout)
    except TaskFailures as exc:
        return {'results':exc.results,'errors':{name:type(error).__name__ for name,error in exc.errors.items()}}
    return {'results':results,'errors':{}}

async def concurrent_batches(tasks,*,size=4,workers=4,timeout=10):
    results={}
    for batch in task_batches(tasks,size=size,workers=workers):results.update(await concurrent(batch,workers=workers,timeout=timeout))
    return results

async def concurrent_selected(tasks,names,*,workers=4,timeout=10):
    return await concurrent(task_subset(tasks,names,workers=workers),workers=workers,timeout=timeout)

def task_report_summary(report):
    if not isinstance(report,dict) or set(report)!={'results','errors'} or any(not isinstance(v,dict) for v in report.values()) or set(report['results'])&set(report['errors']):raise ValueError('Invalid task report')
    return {'completed':len(report['results']),'failed':len(report['errors']),'successful':not report['errors']}

def task_report_require(report):
    if not task_report_summary(report)['successful']:raise RuntimeError('Task batch failed')
    return dict(report['results'])

async def concurrent_values(tasks,*,workers=4,timeout=10):
    return tuple((await concurrent(tasks,workers=workers,timeout=timeout)).values())

async def concurrent_map(items,handler,*,workers=4,timeout=10):
    from itertools import islice
    if not callable(handler):raise TypeError('Handler required')
    rows=tuple(islice(items,101))
    if len(rows)>100:raise ValueError('Too many items')
    async def invoke(item):return await handler(item)
    tasks={str(i):(lambda item=item:invoke(item)) for i,item in enumerate(rows)}
    if not tasks:return ()
    return await concurrent_values(tasks,workers=workers,timeout=timeout)
