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

    def has(self,name):
        return isinstance(name,str) and name in self._handlers

    def register_if_missing(self,name,handler):
        if self.has(name): return False
        self.register(name,handler)
        return True

    def forget(self,name):
        return self._handlers.pop(name,None) is not None

    def count(self):
        return len(self._handlers)

    def missing(self,names):
        if not isinstance(names,(list,tuple)) or len(names)>100 or any(not isinstance(n,str) or not n for n in names): raise ValueError('Invalid command selection')
        return tuple(dict.fromkeys(n for n in names if not self.has(n)))

    def dispatch_sync_if(self,condition,name,payload=None):
        if type(condition) is not bool: raise TypeError('Expected boolean condition')
        return self.dispatch_sync(name,payload) if condition else None

    def dispatch_sync_many(self,items):
        if not isinstance(items,(tuple,list)) or not 1<=len(items)<=100 or any(not isinstance(item,(tuple,list)) or len(item)!=2 or not self.has(item[0]) for item in items): raise ValueError('Invalid command batch')
        return tuple(self.dispatch_sync(name,payload) for name,payload in items)

    def dispatch_if(self,condition,name,payload=None,*,delay=0,session=None):
        if type(condition) is not bool: raise TypeError('Expected boolean condition')
        return self.dispatch(name,payload,delay=delay,session=session) if condition else None

    def dispatch_unless(self,condition,name,payload=None,*,delay=0,session=None):
        if type(condition) is not bool: raise TypeError('Expected boolean condition')
        return self.dispatch_if(not condition,name,payload,delay=delay,session=session)

    def dispatch_many(self,items,*,session=None):
        from pyweb.queue_transactional_dispatch_batch import dispatch_checked
        from pyweb.orm_tools import savepoint
        if self.queue is None: raise RuntimeError('Queue not configured')
        if not isinstance(items,(tuple,list)) or not 1<=len(items)<=100 or any(not isinstance(item,(tuple,list)) or len(item)!=3 or not self.has(item[0]) for item in items): raise ValueError('Invalid command batch')
        if session is not None:
            with savepoint(session):
                return dispatch_checked(self.queue,items,session=session)
        with self.queue.db.transaction() as current:
            return dispatch_checked(self.queue,items,session=current)
