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

    def count(self):
        with self._lock:
            return len(self._callbacks)

    def snapshot(self):
        with self._lock:
            return dict(self._callbacks)

    def missing(self, *names):
        with self._lock:
            return tuple(n for n in dict.fromkeys(map(_name, names)) if n not in self._callbacks)

    def clone(self):
        result = Macros()
        result._callbacks.update(self.snapshot())
        return result

    def select(self, *names):
        result = Macros()
        with self._lock:
            result._callbacks.update({n: self._callbacks[_name(n)] for n in names})
        return result

    def rename(self, old, new):
        old, new = _name(old), _name(new)
        with self._lock:
            if old not in self._callbacks:
                raise KeyError(old)
            if old != new and new in self._callbacks:
                raise ValueError("Duplicate macro")
            self._callbacks = {new if k == old else k: v for k, v in self._callbacks.items()}
        return self

    def forget_many(self, *names):
        names = tuple(dict.fromkeys(map(_name, names)))
        with self._lock:
            return sum(self._callbacks.pop(n, None) is not None for n in names)

    def compare_and_replace(self, name, expected, replacement):
        name = _name(name)
        if not callable(expected) or not callable(replacement):
            raise TypeError("Expected callbacks")
        with self._lock:
            if self._callbacks.get(name) is not expected:
                return False
            self._callbacks[name] = replacement
            return True

    def resolve_or(self, name, default):
        if not callable(default):
            raise TypeError("Expected fallback callback")
        with self._lock:
            return self._callbacks.get(_name(name), default)

    def merge(self, other, *, replace=False):
        if not isinstance(other, Macros) or type(replace) is not bool:
            raise TypeError("Invalid registry merge")
        incoming = other.snapshot()
        with self._lock:
            if not replace and self._callbacks.keys() & incoming.keys():
                raise ValueError("Duplicate macro")
            self._callbacks.update(incoming)
        return self
