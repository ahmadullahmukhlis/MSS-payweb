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

