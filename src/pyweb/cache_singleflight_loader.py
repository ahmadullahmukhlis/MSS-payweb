from concurrent.futures import Future
from threading import Lock,get_ident
from math import isfinite

class SingleFlight:
    """Bounded in-process synchronous load coalescing.

    Wait deadlines apply to followers only, not the leader's callback. Direct
    dependencies between participating threads are checked for cycles.
    """
    def __init__(self,maximum=100,*,max_waiters=1000):
        if type(maximum) is not int or not 1<=maximum<=10000:
            raise ValueError("Invalid flight capacity")
        if type(max_waiters) is not int or not 1<=max_waiters<=100000:
            raise ValueError("Invalid waiter capacity")
        self._lock=Lock()
        self._pending={}
        self._waiting={}
        self._maximum,self._max_waiters=maximum,max_waiters
        self._started=self._joined=self._failed=0

    def statistics(self):
        with self._lock:
            return {"started":self._started,"joined":self._joined,
                    "failed":self._failed,"pending":len(self._pending),
                    "waiting":len(self._waiting)}

    def load(self,key,loader,*,timeout=None):
        if not callable(loader):raise TypeError("Expected loader")
        if timeout is not None and (type(timeout) not in (int,float)
                or not isfinite(timeout) or not 0<=timeout<=86400):
            raise ValueError("Invalid follower timeout")
        owner=get_ident()
        with self._lock:
            entry=self._pending.get(key)
            leader=entry is None
            if leader:
                if len(self._pending)>=self._maximum:
                    raise OverflowError("Flight capacity exceeded")
                entry=[Future(),owner,0]
                self._pending[key]=entry
                self._started+=1
            else:
                target=entry[1]
                while target is not None:
                    if target==owner:raise RuntimeError("Cyclic single-flight dependency")
                    target=self._waiting.get(target)
                if entry[2]>=self._max_waiters:
                    raise OverflowError("Flight waiter capacity exceeded")
                entry[2]+=1
                self._joined+=1
                self._waiting[owner]=entry[1]
        future=entry[0]
        if not leader:
            try:return future.result(timeout=timeout)
            finally:
                with self._lock:
                    entry[2]-=1
                    self._waiting.pop(owner,None)
        try:
            from .orm_tools import sync_call
            value=sync_call(loader)
            future.set_result(value)
            return value
        except BaseException as exc:
            with self._lock:self._failed+=1
            future.set_exception(exc)
            raise
        finally:
            with self._lock:
                if self._pending.get(key) is entry:self._pending.pop(key)

class AsyncSingleFlight:
    """Coalesce in-flight async loads on a single event loop."""
    def __init__(self,maximum=100,*,max_waiters=1000):
        if type(maximum) is not int or not 1<=maximum<=10000: raise ValueError("Invalid capacity")
        self._maximum=maximum;self._tasks={};self._loop=None;self._closed=False
        if type(max_waiters) is not int or not 1<=max_waiters<=100000:
            raise ValueError("Invalid waiter capacity")
        self._max_waiters=max_waiters
        self._waiters={}
        self._waiting={}
        self._started=self._joined=self._failed=0

    def _bind(self):
        import asyncio
        loop=asyncio.get_running_loop()
        if self._loop is None: self._loop=loop
        if loop is not self._loop: raise RuntimeError("Different event loop")
        return loop

    async def load(self,key,loader):
        import asyncio,inspect
        loop=self._bind()
        if self._closed: raise RuntimeError("Loader closed")
        if not callable(loader): raise TypeError("Expected loader")
        task=self._tasks.get(key)
        owner=asyncio.current_task()
        if task is owner: raise RuntimeError("Recursive load")
        if task is not None and self._waiters.get(task,0)>=self._max_waiters:
            raise OverflowError("Flight waiter capacity exceeded")
        # Follow direct load-to-load dependencies before joining a flight.
        target=task
        while target is not None:
            if target is owner:raise RuntimeError("Cyclic single-flight dependency")
            target=self._waiting.get(target)
        if task is None:
            if len(self._tasks)>=self._maximum: raise OverflowError("Flight capacity exceeded")
            async def execute():
                try:
                    result=loader()
                    if not inspect.isawaitable(result): raise TypeError("Expected async loader")
                    return await result
                except BaseException:
                    self._failed+=1
                    raise
            task=loop.create_task(execute());self._tasks[key]=task;self._started+=1
            def cleanup(done):
                if self._tasks.get(key) is done: self._tasks.pop(key,None)
                if not done.cancelled(): done.exception()
            task.add_done_callback(cleanup)
        else: self._joined+=1
        self._waiters[task]=self._waiters.get(task,0)+1
        self._waiting[owner]=task
        try:return await asyncio.shield(task)
        finally:
            self._waiting.pop(owner,None)
            count=self._waiters[task]-1
            if count:self._waiters[task]=count
            else:self._waiters.pop(task,None)

    async def load_with_timeout(self,key,loader,seconds):
        import asyncio,math
        if type(seconds) not in (int,float) or not math.isfinite(seconds) or seconds<=0: raise ValueError("Invalid timeout")
        async with asyncio.timeout(seconds): return await self.load(key,loader)

    async def load_many(self,loaders):
        import asyncio
        if not isinstance(loaders,dict) or len(loaders)>self._maximum or any(not callable(v) for v in loaders.values()): raise ValueError("Invalid loader inventory")
        values=await asyncio.gather(*(self.load(k,v) for k,v in loaders.items()))
        return dict(zip(loaders,values))

    def pending(self):
        self._bind();return tuple(self._tasks)

    def active(self,key):
        self._bind();return key in self._tasks

    def remaining(self):
        self._bind();return max(0,self._maximum-len(self._tasks))

    def statistics(self):
        self._bind();return {"started":self._started,"joined":self._joined,"failed":self._failed,"pending":len(self._tasks)}

    async def wait(self):
        import asyncio
        self._bind();tasks=tuple(self._tasks.values())
        if asyncio.current_task() in tasks: raise RuntimeError("Cannot wait on itself")
        return tuple(await asyncio.gather(*(asyncio.shield(t) for t in tasks),return_exceptions=True))

    async def cancel(self,key):
        import asyncio
        self._bind();task=self._tasks.get(key)
        if task is None: return False
        if task is asyncio.current_task(): raise RuntimeError("Cannot cancel itself")
        task.cancel();await asyncio.gather(task,return_exceptions=True)
        return True

    async def close(self):
        import asyncio
        self._bind();tasks=tuple(self._tasks.values())
        if asyncio.current_task() in tasks: raise RuntimeError("Cannot close itself")
        self._closed=True
        for task in tasks: task.cancel()
        await asyncio.gather(*tasks,return_exceptions=True)
        self._tasks.clear()

def singleflight_inventory(loaders,*,maximum=100):
    if type(maximum) is not int or not 1<=maximum<=10000 or not isinstance(loaders,dict) or len(loaders)>maximum or any(not callable(v) for v in loaders.values()): raise ValueError('Invalid loader inventory')
    return dict(loaders)

def singleflight_validate_report(report):
    if not isinstance(report,dict) or set(report) not in ({'started','joined','failed','pending'},{'started','joined','failed','pending','waiting'}) or any(type(v) is not int or v<0 for v in report.values()) or report['failed']>report['started'] or report['pending']>report['started'] or report.get('waiting',0)>report['joined']: raise ValueError('Invalid statistics')
    return dict(report)

def singleflight_stats_delta(before,after):
    a,b=map(singleflight_validate_report,(before,after))
    if a.keys()!=b.keys():raise ValueError('Statistics formats differ')
    result={k:b[k]-a[k] for k in a}
    if any(result[k]<0 for k in ('started','joined','failed')): raise ValueError('Counters moved backward')
    return result

def singleflight_report(report):
    from fractions import Fraction
    row=singleflight_validate_report(report);total=row['started']+row['joined']
    return {**row,'requests':total,'coalesced_ratio':Fraction(row['joined'],total) if total else None,'failure_ratio':Fraction(row['failed'],row['started']) if row['started'] else None}

def singleflight_timeout_policy(seconds):
    from math import isfinite
    if type(seconds) not in (int,float) or not isfinite(seconds) or not 0<seconds<=3600: raise ValueError('Invalid timeout')
    return seconds

async def singleflight_load_batch(flight,loaders,*,timeout,maximum=100):
    import asyncio
    rows=singleflight_inventory(loaders,maximum=maximum);singleflight_timeout_policy(timeout)
    async with asyncio.timeout(timeout): return await flight.load_many(rows)

async def singleflight_load_outcomes(flight,loaders,*,timeout,maximum=100):
    import asyncio
    rows=singleflight_inventory(loaders,maximum=maximum);singleflight_timeout_policy(timeout)
    async def one(key,loader):
        try: return {'ok':True,'value':await flight.load(key,loader)}
        except Exception as exc: return {'ok':False,'error_type':type(exc).__name__}
    async with asyncio.timeout(timeout): values=await asyncio.gather(*(one(k,v) for k,v in rows.items()))
    return dict(zip(rows,values))

def singleflight_require_idle(flight):
    rows=flight.statistics()
    if rows['pending']: raise RuntimeError('Flight still pending')
    return singleflight_validate_report(rows)

async def singleflight_wait_bounded(flight,seconds):
    import asyncio
    singleflight_timeout_policy(seconds)
    async with asyncio.timeout(seconds): return await flight.wait()

async def singleflight_run_observed(flight,loaders,*,timeout,maximum=100):
    before=flight.statistics();values=await singleflight_load_outcomes(flight,loaders,timeout=timeout,maximum=maximum);after=flight.statistics()
    return {'outcomes':values,'delta':singleflight_stats_delta(before,after)}
