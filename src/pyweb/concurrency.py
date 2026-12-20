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
