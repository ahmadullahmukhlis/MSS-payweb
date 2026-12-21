from concurrent.futures import Future
from threading import Lock,get_ident

class SingleFlight:
    """Coalesce concurrent loads for the same key in one process."""
    def __init__(self):
        self._lock=Lock()
        self._pending={}
    def load(self,key,loader):
        if not callable(loader): raise TypeError("Expected loader")
        with self._lock:
            entry=self._pending.get(key)
            leader=entry is None
            if entry is not None:
                future,owner=entry
                if owner==get_ident():raise RuntimeError('Recursive single-flight load')
            if leader:
                future=Future()
                self._pending[key]=(future,get_ident())
        if not leader: return future.result()
        try:
            from .orm_tools import sync_call
            value=sync_call(loader)
            future.set_result(value)
            return value
        except BaseException as exc:
            future.set_exception(exc)
            raise
        finally:
            with self._lock: self._pending.pop(key,None)

class AsyncSingleFlight:
    """Coalesce in-flight async loads on a single event loop."""
    def __init__(self,maximum=100):
        if type(maximum) is not int or not 1<=maximum<=10000: raise ValueError("Invalid capacity")
        self._maximum=maximum;self._tasks={};self._loop=None;self._closed=False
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
        if task is asyncio.current_task(): raise RuntimeError("Recursive load")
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
        return await asyncio.shield(task)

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
