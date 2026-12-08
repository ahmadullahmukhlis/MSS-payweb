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
