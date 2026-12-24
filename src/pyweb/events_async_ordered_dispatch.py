import inspect

class AsyncEventBus:
    def __init__(self):self._listeners={}
    def listen(self,name,callback):
        if not isinstance(name,str) or not name or not callable(callback):raise ValueError("Invalid listener")
        self._listeners.setdefault(name,[]).append(callback)
    async def dispatch(self,name,payload=None):
        results=[]
        for listener in tuple(self._listeners.get(name,())):
            value=listener(payload)
            if inspect.isawaitable(value):value=await value
            results.append(value)
        return results

    def event_names(self):
        return tuple(sorted(self._listeners))

    def listeners(self,name):
        return tuple(self._listeners.get(name,()))

    def listener_count(self,name):
        return len(self.listeners(name))

    def remove_listener(self,name,callback):
        listeners=self._listeners.get(name,[])
        for i,current in enumerate(listeners):
            if current is callback:
                del listeners[i]
                if not listeners:self._listeners.pop(name,None)
                return True
        return False

    def listen_once(self,name,callback):
        if not callable(callback):raise TypeError("Callback required")
        async def once(payload):
            if not self.remove_listener(name,once):return None
            value=callback(payload)
            return await value if inspect.isawaitable(value) else value
        self.listen(name,once)
        return once

    def listen_many(self,name,callbacks):
        if not isinstance(name,str) or not name or not isinstance(callbacks,(tuple,list)) or not 1<=len(callbacks)<=100 or any(not callable(c) for c in callbacks):raise ValueError("Invalid listeners")
        for callback in callbacks:self.listen(name,callback)
        return len(callbacks)

    def clear_listeners(self,name):
        return len(self._listeners.pop(name,()))

    async def dispatch_required(self,name,payload=None):
        if not self.listener_count(name):raise LookupError("No listeners")
        return await self.dispatch(name,payload)

    async def dispatch_batch(self,entries):
        if not isinstance(entries,(tuple,list)) or not 1<=len(entries)<=100 or any(not isinstance(e,(tuple,list)) or len(e)!=2 or not isinstance(e[0],str) or not e[0] for e in entries):raise ValueError("Invalid event batch")
        return tuple([await self.dispatch(name,payload) for name,payload in entries])

    async def dispatch_report(self,name,payload=None):
        import time
        start=time.monotonic();results=await self.dispatch(name,payload)
        return {"event":name,"completed":len(results),"results":results,"seconds":time.monotonic()-start}

    async def dispatch_isolated(self,name,payload=None):
        from copy import deepcopy
        results=[]
        for callback in self.listeners(name):
            v=callback(deepcopy(payload)); results.append(await v if inspect.isawaitable(v) else v)
        return results

    async def dispatch_until(self,name,payload,predicate):
        if not callable(predicate): raise TypeError("Expected predicate")
        for callback in self.listeners(name):
            v=callback(payload); v=await v if inspect.isawaitable(v) else v
            decision=predicate(v); decision=await decision if inspect.isawaitable(decision) else decision
            if type(decision) is not bool: raise TypeError("Expected boolean")
            if decision: return v
        return None

    async def dispatch_timeout(self,name,payload=None,*,seconds=5):
        import asyncio,math
        if type(seconds) not in (int,float) or not math.isfinite(seconds) or not 0<seconds<=3600: raise ValueError("Invalid timeout")
        timer=asyncio.timeout(seconds)
        async with timer:result=await self.dispatch(name,payload)
        if timer.expired():raise TimeoutError('Dispatch deadline exceeded')
        return result

    async def dispatch_settled(self,name,payload=None):
        results=[]
        for callback in self.listeners(name):
            try:
                v=callback(payload); v=await v if inspect.isawaitable(v) else v
            except Exception as exc: results.append({"ok":False,"error":exc})
            else: results.append({"ok":True,"value":v})
        return results

    async def dispatch_concurrent(self,name,payload=None,*,maximum=10):
        import asyncio
        if type(maximum) is not int or not 1<=maximum<=100: raise ValueError("Invalid concurrency")
        callbacks=self.listeners(name); sem=asyncio.Semaphore(maximum)
        async def invoke(callback):
            async with sem:
                v=callback(payload); return await v if inspect.isawaitable(v) else v
        async with asyncio.TaskGroup() as group: tasks=[group.create_task(invoke(c)) for c in callbacks]
        return [t.result() for t in tasks]

    def listen_unique(self,name,callback):
        if any(c is callback for c in self.listeners(name)): return False
        self.listen(name,callback); return True

    def replace_listeners(self,name,callbacks):
        if not isinstance(name,str) or not name or not isinstance(callbacks,(list,tuple)) or len(callbacks)>100 or any(not callable(c) for c in callbacks): raise ValueError("Invalid listeners")
        if callbacks: self._listeners[name]=list(callbacks)
        else: self.clear_listeners(name)
        return self

    def listener_inventory(self):
        return {n:self.listener_count(n) for n in self.event_names()}

    async def dispatch_selected(self,name,payload,indices):
        callbacks=self.listeners(name)
        if not isinstance(indices,(list,tuple)) or len(set(indices))!=len(indices) or any(type(i) is not int or not 0<=i<len(callbacks) for i in indices): raise ValueError("Invalid listener indices")
        result=[]
        for i in indices:
            v=callbacks[i](payload); result.append(await v if inspect.isawaitable(v) else v)
        return result

    async def dispatch_transform(self,name,payload):
        for callback in self.listeners(name):
            v=callback(payload); payload=await v if inspect.isawaitable(v) else v
        return payload


    async def dispatch_concurrent_settled(self,name,payload=None,*,maximum=10,
                                          timeout=None,isolate=False):
        """Bound worker count and preserve registration order in the results.

        External cancellation propagates. A total timeout cancels unfinished
        work; it does not claim that already-started effects were rolled back.
        """
        import asyncio
        import math
        from copy import deepcopy
        if (type(maximum) is not int or not 1<=maximum<=100 or type(isolate) is not bool
                or timeout is not None and (type(timeout) not in (int,float)
                    or not math.isfinite(timeout) or not 0<timeout<=3600)):
            raise ValueError("Invalid dispatch policy")
        callbacks=self.listeners(name)
        if len(callbacks)>1000:
            raise ValueError("Listener budget exceeded")
        results=[None]*len(callbacks)
        work=iter(enumerate(callbacks))

        async def worker():
            for index,callback in work:
                try:
                    value=callback(deepcopy(payload) if isolate else payload)
                    if inspect.isawaitable(value):
                        value=await value
                except Exception as exc:
                    results[index]={"ok":False,"error":exc}
                else:
                    results[index]={"ok":True,"value":value}

        timer=asyncio.timeout(timeout)
        async with timer:
            async with asyncio.TaskGroup() as group:
                for _ in range(min(maximum,len(callbacks))):
                    group.create_task(worker())
        if timer.expired():raise TimeoutError('Dispatch deadline exceeded')
        # TaskGroup treats a child CancelledError as cancellation rather than
        # a failure. Do not silently report incomplete dispatch as successful.
        if any(row is None for row in results):
            raise asyncio.CancelledError("Listener cancelled")
        return results


    async def dispatch_authorized_batch(self,entries,*,actor,authorize,isolate=True):
        """Pin listeners and payloads before policy evaluation.

        This controls admission; listener side effects are not transactional.
        """
        from copy import deepcopy
        if (not isinstance(entries,(list,tuple)) or not 1<=len(entries)<=100
                or type(isolate) is not bool):
            raise ValueError("Invalid event batch")
        if actor is None or not callable(authorize):raise PermissionError("Event denied")
        plans=[]
        count=0
        for row in entries:
            if not isinstance(row,(tuple,list)) or len(row)!=2:
                raise ValueError("Invalid event entry")
            name,payload=row
            if not isinstance(name,str) or not 1<=len(name)<=200:
                raise ValueError("Invalid event name")
            callbacks=self.listeners(name)
            count+=len(callbacks)
            if count>1000:raise ValueError("Listener budget exceeded")
            plans.append((name,deepcopy(payload),callbacks))
        for name,payload,_ in plans:
            decision=authorize(actor,name,deepcopy(payload))
            if inspect.isawaitable(decision):decision=await decision
            if decision is not True:raise PermissionError("Event denied")
        results=[]
        for name,payload,callbacks in plans:
            values=[]
            for callback in callbacks:
                value=callback(deepcopy(payload) if isolate else payload)
                values.append(await value if inspect.isawaitable(value) else value)
            results.append({"event":name,"results":values})
        return tuple(results)
