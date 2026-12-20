import inspect
import re

class Bus:
    """Dispatch only explicitly registered application command handlers."""
    def __init__(self,queue=None):
        self.queue=queue
        self._handlers={}
    def register(self,name,handler):
        if not isinstance(name,str) or not re.fullmatch(r"[A-Za-z0-9_.:-]{1,160}",name) or name in self._handlers or len(self._handlers)>=1000:
            raise ValueError("Invalid or duplicate command")
        if not callable(handler) or inspect.iscoroutinefunction(handler):raise TypeError("Synchronous handler required")
        self._handlers[name]=handler
        return self
    def dispatch_sync(self,name,payload=None):
        if not isinstance(name,str) or name not in self._handlers:raise ValueError("Unknown command")
        result=self._handlers[name](payload)
        if inspect.isawaitable(result):
            if inspect.iscoroutine(result):result.close()
            raise TypeError("Synchronous handler required")
        return result
    def dispatch(self,name,payload=None,*,delay=0,session=None):
        if self.queue is None:raise RuntimeError("Queue not configured")
        if not isinstance(name,str) or name not in self._handlers:raise ValueError("Unknown command")
        return self.queue.dispatch(name,payload,delay=delay,session=session)
    def names(self):return tuple(sorted(self._handlers))
