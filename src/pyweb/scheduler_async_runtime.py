import asyncio
import inspect
import math
from dataclasses import dataclass

@dataclass(frozen=True)
class PeriodicTask:
    name:str
    interval:float
    callback:object
    timeout:float

def periodic_task(name,interval,callback,*,timeout=30):
    if not isinstance(name,str) or not name or len(name)>128 or not callable(callback):raise ValueError("Invalid task")
    if any(type(v) not in (int,float) or not math.isfinite(v) or not 0<v<=86400 for v in (interval,timeout)):raise ValueError("Invalid task timing")
    return PeriodicTask(name,float(interval),callback,float(timeout))

class AsyncScheduler:
    """Single event-loop runtime; not a durable or cross-process scheduler."""
    def __init__(self,*,concurrency=4,clock=None):
        if type(concurrency) is not int or not 1<=concurrency<=32:raise ValueError("Invalid concurrency")
        self.concurrency=concurrency
        self.clock=clock
        self._tasks={}
        self._due={}
        self._running={}
        self._results={}
        self._sem=None
    def now(self):
        return asyncio.get_running_loop().time() if self.clock is None else self.clock()
    def register(self,name,interval,callback,*,timeout=30):
        task=periodic_task(name,interval,callback,timeout=timeout)
        if name in self._tasks or len(self._tasks)>=1000:raise ValueError("Duplicate or excessive task")
        self._tasks[name]=task
        self._due[name]=self.now()+task.interval
        return task
    def unregister(self,name):
        if name in self._running:raise RuntimeError("Task is running")
        self._due.pop(name,None)
        self._results.pop(name,None)
        return self._tasks.pop(name,None)
    def due(self):
        now=self.now()
        return tuple(n for n,due in self._due.items() if due<=now and n not in self._running)
    async def _run(self,name):
        task=self._tasks[name]
        try:
            async with self._sem:
                async with asyncio.timeout(task.timeout):
                    value=task.callback()
                    if not inspect.isawaitable(value):raise TypeError("Async callback required")
                    await value
                self._results[name]="completed"
        except Exception as exc:self._results[name]=type(exc).__name__
        finally:self._running.pop(name,None)
    async def tick(self):
        if self._sem is None:self._sem=asyncio.Semaphore(self.concurrency)
        names=self.due()
        now=self.now()
        for name in names:
            interval=self._tasks[name].interval
            self._due[name]+=interval*(1+math.floor((now-self._due[name])/interval))
            self._running[name]=asyncio.create_task(self._run(name))
        return names
    def running(self):
        return tuple(self._running)
    def results(self):
        return dict(self._results)
    async def drain(self):
        await asyncio.gather(*tuple(self._running.values()),return_exceptions=True)
        return self.results()
    async def stop(self):
        tasks=tuple(self._running.values())
        for task in tasks:task.cancel()
        await asyncio.gather(*tasks,return_exceptions=True)
        self._running.clear()
    async def serve(self,stop,*,poll=0.1):
        if type(poll) not in (int,float) or not math.isfinite(poll) or not 0<poll<=60:raise ValueError("Invalid polling")
        try:
            while not stop.is_set():
                await self.tick()
                try:await asyncio.wait_for(stop.wait(),poll)
                except TimeoutError:pass
        finally:await self.stop()
