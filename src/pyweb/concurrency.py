"""Bounded, explicit parallel execution of trusted application callbacks."""
import asyncio
from concurrent.futures import ThreadPoolExecutor
from collections.abc import Mapping
from contextvars import Context


def _tasks(tasks,workers):
    if not isinstance(tasks,Mapping) or len(tasks)>128:
        raise ValueError('Expected at most 128 named tasks')
    if type(workers) is not int or not 1<=workers<=32:
        raise ValueError('Expected 1 to 32 workers')
    items=tuple(tasks.items())
    if any(not isinstance(name,str) or not 1<=len(name)<=120 or not callable(fn) for name,fn in items):
        raise ValueError('Invalid named task')
    return items


class TaskFailures(RuntimeError):
    """Names of failed tasks, with original exceptions available to trusted callers."""
    def __init__(self,errors,results):
        super().__init__('One or more concurrent tasks failed')
        self.errors=errors
        self.results=results


class Concurrency:
    @staticmethod
    def run(tasks,*,workers=4):
        """Run synchronous callbacks in isolated thread contexts, awaiting all outcomes."""
        items=_tasks(tasks,workers)
        results={};errors={}
        with ThreadPoolExecutor(max_workers=workers) as executor:
            futures={name:executor.submit(Context().run,fn) for name,fn in items}
            for name,future in futures.items():
                try:results[name]=future.result()
                except Exception as exc:errors[name]=exc
        if errors:raise TaskFailures(errors,results)
        return results

    @staticmethod
    async def run_async(tasks,*,workers=4, timeout=None):
        """Run async callback factories with a bounded semaphore in isolated contexts."""
        items=_tasks(tasks,workers)
        import math
        if timeout is not None and (type(timeout) not in (int,float) or not math.isfinite(timeout) or not 0 < timeout <= 3600):
            raise ValueError('Invalid task timeout')
        semaphore=asyncio.Semaphore(workers)
        async def invoke(fn):
            async with semaphore:
                async with asyncio.timeout(timeout):
                    return await fn()
        jobs={}
        try:
            for name,fn in items:
                jobs[name]=asyncio.create_task(invoke(fn),context=Context())
            outcomes=await asyncio.gather(*jobs.values(),return_exceptions=True)
        except BaseException:
            for task in jobs.values():task.cancel()
            await asyncio.gather(*jobs.values(),return_exceptions=True)
            raise
        results={};errors={}
        for name,outcome in zip(jobs,outcomes):
            if isinstance(outcome,BaseException):errors[name]=outcome
            else:results[name]=outcome
        if errors:raise TaskFailures(errors,results)
        return results

    @staticmethod
    def settle(tasks,*,workers=4):
        try: return {'results':Concurrency.run(tasks,workers=workers),'errors':{}}
        except TaskFailures as exc: return {'results':exc.results,'errors':exc.errors}

    @staticmethod
    def map(items,callback,*,workers=4):
        from itertools import islice
        if not callable(callback): raise TypeError('Expected callback')
        values=list(islice(items,129))
        if len(values)>128: raise ValueError('Too many items')
        results=Concurrency.run({str(i):lambda item=item:callback(item) for i,item in enumerate(values)},workers=workers)
        return [results[str(i)] for i in range(len(values))]

    @staticmethod
    def filter(items,predicate,*,workers=4):
        from itertools import islice
        values=list(islice(items,129))
        if len(values)>128: raise ValueError('Too many items')
        return [v for v,keep in zip(values,Concurrency.map(values,predicate,workers=workers)) if keep is True]

    @staticmethod
    def partition(items,predicate,*,workers=4):
        from itertools import islice
        values=list(islice(items,129))
        if len(values)>128: raise ValueError('Too many items')
        accepted=[];rejected=[]
        for v,keep in zip(values,Concurrency.map(values,predicate,workers=workers)):
            if type(keep) is not bool: raise TypeError('Expected boolean predicate')
            (accepted if keep else rejected).append(v)
        return accepted,rejected

    @staticmethod
    def all(tasks,*,workers=4):
        return all(value is True for value in Concurrency.run(tasks,workers=workers).values())

    @staticmethod
    def any(tasks,*,workers=4):
        return any(value is True for value in Concurrency.run(tasks,workers=workers).values())

    @staticmethod
    async def settle_async(tasks,*,workers=4,timeout=None):
        try: return {'results':await Concurrency.run_async(tasks,workers=workers,timeout=timeout),'errors':{}}
        except TaskFailures as exc: return {'results':exc.results,'errors':exc.errors}

    @staticmethod
    async def map_async(items,callback,*,workers=4,timeout=None):
        from itertools import islice
        if not callable(callback): raise TypeError('Expected callback')
        values=list(islice(items,129))
        if len(values)>128: raise ValueError('Too many items')
        results=await Concurrency.run_async({str(i):lambda item=item:callback(item) for i,item in enumerate(values)},workers=workers,timeout=timeout)
        return [results[str(i)] for i in range(len(values))]

    @staticmethod
    async def filter_async(items,predicate,*,workers=4,timeout=None):
        from itertools import islice
        values=list(islice(items,129))
        if len(values)>128: raise ValueError('Too many items')
        flags=await Concurrency.map_async(values,predicate,workers=workers,timeout=timeout)
        return [v for v,keep in zip(values,flags) if keep is True]

    @staticmethod
    async def partition_async(items,predicate,*,workers=4,timeout=None):
        from itertools import islice
        values=list(islice(items,129))
        if len(values)>128: raise ValueError('Too many items')
        flags=await Concurrency.map_async(values,predicate,workers=workers,timeout=timeout)
        if any(type(v) is not bool for v in flags): raise TypeError('Expected boolean predicate')
        return ([v for v,flag in zip(values,flags) if flag],[v for v,flag in zip(values,flags) if not flag])

    @staticmethod
    def map_named(items,callback,*,workers=4):
        if not isinstance(items,Mapping) or not callable(callback):
            raise TypeError("Expected mapping and callback")
        return Concurrency.run({key:lambda k=key,v=value:callback(k,v) for key,value in items.items()},workers=workers)

    @staticmethod
    async def map_named_async(items,callback,*,workers=4,timeout=None):
        if not isinstance(items,Mapping) or not callable(callback):
            raise TypeError("Expected mapping and callback")
        return await Concurrency.run_async({key:lambda k=key,v=value:callback(k,v) for key,value in items.items()},workers=workers,timeout=timeout)

    @staticmethod
    def map_settled(items,callback,*,workers=4):
        from itertools import islice
        values=list(islice(items,129))
        if len(values)>128 or not callable(callback):
            raise ValueError("Invalid batch")
        report=Concurrency.settle({str(i):lambda v=v:callback(v) for i,v in enumerate(values)},workers=workers)
        return tuple({"index":i,"value":report["results"][str(i)]} if str(i) in report["results"]
                     else {"index":i,"error":report["errors"][str(i)]} for i in range(len(values)))

    @staticmethod
    async def map_settled_async(items,callback,*,workers=4,timeout=None):
        from itertools import islice
        values=list(islice(items,129))
        if len(values)>128 or not callable(callback):
            raise ValueError("Invalid batch")
        report=await Concurrency.settle_async({str(i):lambda v=v:callback(v) for i,v in enumerate(values)},workers=workers,timeout=timeout)
        return tuple({"index":i,"value":report["results"][str(i)]} if str(i) in report["results"]
                     else {"index":i,"error":report["errors"][str(i)]} for i in range(len(values)))

    @staticmethod
    def map_reduce(items,mapper,reducer,initial,*,workers=4):
        if not callable(reducer):
            raise TypeError("Expected reducer")
        result=initial
        for value in Concurrency.map(items,mapper,workers=workers):
            result=reducer(result,value)
        return result

    @staticmethod
    async def map_reduce_async(items,mapper,reducer,initial,*,workers=4,timeout=None):
        if not callable(reducer):
            raise TypeError("Expected reducer")
        result=initial
        for value in await Concurrency.map_async(items,mapper,workers=workers,timeout=timeout):
            result=await reducer(result,value)
        return result

    @staticmethod
    def zip_map(left,right,callback,*,workers=4):
        from itertools import islice
        a,b=list(islice(left,129)),list(islice(right,129))
        if len(a)!=len(b) or len(a)>128 or not callable(callback):
            raise ValueError("Invalid aligned batch")
        return Concurrency.map(zip(a,b),lambda pair:callback(*pair),workers=workers)

    @staticmethod
    async def zip_map_async(left,right,callback,*,workers=4,timeout=None):
        from itertools import islice
        a,b=list(islice(left,129)),list(islice(right,129))
        if len(a)!=len(b) or len(a)>128 or not callable(callback):
            raise ValueError("Invalid aligned batch")
        return await Concurrency.map_async(zip(a,b),lambda pair:callback(*pair),workers=workers,timeout=timeout)

    @staticmethod
    async def all_async(tasks,*,workers=4,timeout=None):
        return all(value is True for value in (await Concurrency.run_async(tasks,workers=workers,timeout=timeout)).values())

    @staticmethod
    async def any_async(tasks,*,workers=4,timeout=None):
        return any(value is True for value in (await Concurrency.run_async(tasks,workers=workers,timeout=timeout)).values())
