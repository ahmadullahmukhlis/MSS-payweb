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
        self._loop=None
        self._stopping=False
        self._serving=False
        self._last_time=None
    def _bind(self):
        loop=asyncio.get_running_loop()
        if self._loop is None:self._loop=loop
        if self._loop is not loop:raise RuntimeError("Scheduler belongs to another event loop")
        return loop
    def now(self):
        value=asyncio.get_running_loop().time() if self.clock is None else self.clock()
        if type(value) not in (int,float) or not math.isfinite(value):
            raise ValueError("Invalid scheduler clock")
        if self._last_time is not None and value<self._last_time:
            raise ValueError("Scheduler clock moved backward")
        self._last_time=value
        return value
    def register(self,name,interval,callback,*,timeout=30):
        task=periodic_task(name,interval,callback,timeout=timeout)
        if name in self._tasks or len(self._tasks)>=1000:raise ValueError("Duplicate or excessive task")
        due=self.now()+task.interval
        if not math.isfinite(due):raise ValueError("Invalid schedule deadline")
        self._tasks[name]=task
        self._due[name]=due
        return task
    def unregister(self,name):
        if name in self._running:raise RuntimeError("Task is running")
        self._due.pop(name,None)
        self._results.pop(name,None)
        return self._tasks.pop(name,None)
    def _due_at(self,now):
        return tuple(n for n,due in self._due.items() if due<=now and n not in self._running)
    def due(self):
        return self._due_at(self.now())
    async def _run(self,name):
        task=self._tasks[name]
        try:
            async with self._sem:
                async with asyncio.timeout(task.timeout):
                    value=task.callback()
                    if not inspect.isawaitable(value):raise TypeError("Async callback required")
                    await value
                self._results[name]="completed"
        except asyncio.CancelledError:
            self._results[name]="cancelled"
            raise
        except Exception as exc:self._results[name]=type(exc).__name__
    def _finished(self,name,task):
        if self._running.get(name) is task:
            self._running.pop(name,None)
            if task.cancelled():self._results[name]="cancelled"
        if not task.cancelled():task.exception()
    async def tick(self):
        loop=self._bind()
        if self._stopping:return ()
        if self._sem is None:self._sem=asyncio.Semaphore(self.concurrency)
        now=self.now()
        names=self._due_at(now)
        deadlines={}
        for name in names:
            interval=self._tasks[name].interval
            next_due=self._due[name]+interval*(1+math.floor((now-self._due[name])/interval))
            if not math.isfinite(next_due) or next_due<=now:
                raise ValueError("Schedule deadline cannot advance")
            deadlines[name]=next_due
        for name in names:
            self._due[name]=deadlines[name]
            task=loop.create_task(self._run(name))
            self._running[name]=task
            task.add_done_callback(lambda done,n=name:self._finished(n,done))
        return names
    def running(self):
        return tuple(self._running)
    def results(self):
        return dict(self._results)
    async def drain(self):
        self._bind()
        tasks=tuple(self._running.values())
        if asyncio.current_task() in tasks:raise RuntimeError("Scheduler cannot drain itself")
        await asyncio.gather(*(asyncio.shield(t) for t in tasks),return_exceptions=True)
        return self.results()
    async def stop(self):
        self._bind()
        tasks=tuple(self._running.values())
        if asyncio.current_task() in tasks:raise RuntimeError("Scheduler cannot stop itself")
        if self._stopping:raise RuntimeError("Scheduler stop already in progress")
        self._stopping=True
        try:
            for task in tasks:task.cancel()
            await asyncio.gather(*tasks,return_exceptions=True)
        finally:self._stopping=False
    async def serve(self,stop,*,poll=0.1):
        if type(poll) not in (int,float) or not math.isfinite(poll) or not 0<poll<=60:raise ValueError("Invalid polling")
        self._bind()
        if self._serving:raise RuntimeError("Scheduler already serving")
        self._serving=True
        try:
            while not stop.is_set():
                await self.tick()
                try:await asyncio.wait_for(stop.wait(),poll)
                except TimeoutError:pass
        finally:
            try:await self.stop()
            finally:self._serving=False
