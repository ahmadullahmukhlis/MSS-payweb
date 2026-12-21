"""Application-owned macros without modifying Python class globals."""
from threading import RLock
from collections.abc import Mapping
import re

def _name(name):
    if not isinstance(name,str) or not re.fullmatch(r'[A-Za-z][A-Za-z0-9_]{0,79}',name):
        raise ValueError('Invalid macro name')
    return name

class Macros:
    def __init__(self):
        self._callbacks={}
        self._lock=RLock()

    def register(self,name,callback,*,replace=False):
        name=_name(name)
        if not callable(callback) or type(replace) is not bool: raise TypeError('Invalid macro registration')
        with self._lock:
            if name in self._callbacks and not replace: raise ValueError('Duplicate macro')
            self._callbacks[name]=callback
        return self

    def register_if(self,name,callback):
        name=_name(name)
        with self._lock:
            if name in self._callbacks: return False
            self.register(name,callback)
            return True

    def register_many(self,callbacks):
        if not isinstance(callbacks,Mapping) or len(callbacks)>100 or any(not callable(fn) for fn in callbacks.values()):
            raise ValueError('Invalid macro mapping')
        names=tuple(map(_name,callbacks))
        with self._lock:
            if any(name in self._callbacks for name in names): raise ValueError('Duplicate macro')
            self._callbacks.update(callbacks)
        return self

    def has(self,name):
        with self._lock: return _name(name) in self._callbacks

    def names(self):
        with self._lock: return tuple(self._callbacks)

    def forget(self,name):
        with self._lock: return self._callbacks.pop(_name(name),None) is not None

    def clear(self):
        with self._lock:
            count=len(self._callbacks)
            self._callbacks.clear()
            return count

    def resolve(self,name):
        with self._lock: return self._callbacks[_name(name)]

    def call(self,name,*args,**kwargs):
        from .orm_tools import sync_call
        return sync_call(self.resolve(name),*args,**kwargs)

    async def call_async(self,name,*args,**kwargs):
        from inspect import isawaitable
        result=self.resolve(name)(*args,**kwargs)
        return await result if isawaitable(result) else result
