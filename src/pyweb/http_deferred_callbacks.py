import asyncio
import inspect
import math
from contextvars import ContextVar
from threading import RLock
from dataclasses import dataclass

_current=ContextVar("pyweb_deferred_queue",default=None)

@dataclass(frozen=True)
class DeferredResult:
    name:str
    status:str

def deferred_timeout(seconds):
    if type(seconds) not in (int,float) or not math.isfinite(seconds) or not 0<seconds<=300:raise ValueError("Invalid callback timeout")
    return float(seconds)

class DeferredQueue:
    """Process-local best-effort callbacks. Use durable jobs for critical work."""
    def __init__(self,*,maximum=32):
        if type(maximum) is not int or not 1<=maximum<=100:raise ValueError("Invalid callback budget")
        self.maximum=maximum
        self._callbacks={}
        self._closed=False
        self._lock=RLock()
    def add(self,name,callback,*,timeout=10,always=False):
        if not isinstance(name,str) or not name or len(name)>100 or not inspect.iscoroutinefunction(callback):raise ValueError("Expected named async callback")
        if type(always) is not bool:raise ValueError('Invalid always policy')
        timeout=deferred_timeout(timeout)
        with self._lock:
            if self._closed:raise RuntimeError("Deferred queue closed")
            if name in self._callbacks or len(self._callbacks)>=self.maximum:raise ValueError("Duplicate callback or capacity exceeded")
            self._callbacks[name]=(callback,timeout,always)
        return name

    def add_many(self,callbacks):
        """Register a bounded mapping of names to (async callback, timeout)."""
        if not isinstance(callbacks,dict) or not 1<=len(callbacks)<=self.maximum:
            raise ValueError("Invalid callback inventory")
        prepared={}
        for name,row in callbacks.items():
            if not isinstance(row,(tuple,list)) or len(row)!=2:
                raise ValueError("Expected callback and timeout")
            callback,timeout=row
            if not isinstance(name,str) or not name or len(name)>100 or not inspect.iscoroutinefunction(callback):
                raise ValueError("Expected named async callback")
            prepared[name]=(callback,deferred_timeout(timeout),False)
        with self._lock:
            if self._closed:raise RuntimeError("Deferred queue closed")
            if self._callbacks.keys()&prepared.keys() or len(self._callbacks)+len(prepared)>self.maximum:
                raise ValueError("Duplicate callback or capacity exceeded")
            self._callbacks.update(prepared)
        return tuple(prepared)

    def cancel(self,name):
        with self._lock:
            if self._closed:raise RuntimeError("Deferred queue closed")
            return self._callbacks.pop(name,None) is not None
    def pending(self):
        with self._lock:return tuple(self._callbacks)
    def discard(self):
        with self._lock:
            self._callbacks.clear()
            self._closed=True
    def contains(self, name):
        with self._lock:
            return name in self._callbacks

    def remaining_capacity(self):
        with self._lock:
            return 0 if self._closed else self.maximum - len(self._callbacks)

    def replace(self, name, callback, *, timeout=10):
        if not inspect.iscoroutinefunction(callback):
            raise ValueError("Expected async callback")
        timeout = deferred_timeout(timeout)
        with self._lock:
            if self._closed:
                raise RuntimeError("Deferred queue closed")
            if name not in self._callbacks:
                raise KeyError(name)
            self._callbacks[name] = (callback, timeout, self._callbacks[name][2])
        return name

    def cancel_many(self, names):
        if not isinstance(names, (list, tuple)) or len(names) > 100 or any(not isinstance(name, str) for name in names):
            raise ValueError("Invalid callback selection")
        with self._lock:
            if self._closed:
                raise RuntimeError("Deferred queue closed")
            removed = tuple(name for name in dict.fromkeys(names) if name in self._callbacks)
            for name in removed:
                del self._callbacks[name]
            return removed

    def move_to_end(self, name):
        with self._lock:
            if self._closed:
                raise RuntimeError("Deferred queue closed")
            if name not in self._callbacks:
                raise KeyError(name)
            self._callbacks[name] = self._callbacks.pop(name)
        return name

    async def run(self,*,total_timeout=None,successful=True):
        if type(successful) is not bool:raise ValueError('Invalid response outcome')
        budget=None if total_timeout is None else deferred_timeout(total_timeout)
        with self._lock:
            if self._closed:raise RuntimeError("Deferred queue closed")
            self._closed=True
            callbacks=tuple(self._callbacks.items())
            self._callbacks.clear()
        results=[]
        loop=asyncio.get_running_loop()
        end=None if budget is None else loop.time()+budget
        for name,(callback,timeout,always) in callbacks:
            if not successful and not always:
                results.append(DeferredResult(name,'skipped'))
                continue
            remaining=timeout if end is None else min(timeout,end-loop.time())
            if remaining<=0:
                results.append(DeferredResult(name,"skipped"))
                continue
            timer=asyncio.timeout(remaining)
            try:
                async with timer:
                    await callback()
                status="timeout" if timer.expired() else "completed"
            except TimeoutError:
                status="timeout" if timer.expired() else "failed"
            except Exception:
                status="failed"
            results.append(DeferredResult(name,status))
        return tuple(results)

def current_deferred():
    queue=_current.get()
    if queue is None:raise RuntimeError("No deferred callback scope")
    return queue

def defer(name,callback,*,timeout=10,always=False):
    return current_deferred().add(name,callback,timeout=timeout,always=always)

class DeferredMiddleware:
    def __init__(self,app,*,maximum=32,observe=None,total_timeout=None):
        if not callable(app):raise TypeError("Expected ASGI application")
        self.app=app
        self.total_timeout=None if total_timeout is None else deferred_timeout(total_timeout)
        DeferredQueue(maximum=maximum)
        if observe is not None and not callable(observe):raise TypeError("Invalid observer")
        self.maximum=maximum
        self.observe=observe
    async def __call__(self,scope,receive,send):
        if scope.get("type")!="http":return await self.app(scope,receive,send)
        queue=DeferredQueue(maximum=self.maximum)
        token=_current.set(queue)
        status=None
        complete=False
        async def track(message):
            nonlocal status,complete
            await send(message)
            if message["type"]=="http.response.start":status=message["status"]
            elif message["type"]=="http.response.body" and not message.get("more_body",False):complete=True
        try:
            await self.app(scope,receive,track)
            if complete and status is not None:
                results=await queue.run(total_timeout=self.total_timeout,successful=200<=status<400)
                if self.observe is not None:
                    from .orm_tools import sync_call
                    try:
                        sync_call(self.observe,results)
                    except Exception:
                        # Observability must not break an already-sent response.
                        pass
            else:queue.discard()
        finally:
            queue.discard()
            _current.reset(token)

def install_deferred(app,**options):
    app.add_middleware(DeferredMiddleware,**options)
    return app
