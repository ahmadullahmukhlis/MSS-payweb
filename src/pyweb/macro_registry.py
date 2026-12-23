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

    def has_all(self, *names):
        selected = tuple(map(_name, names))
        with self._lock:
            return all(name in self._callbacks for name in selected)

    def has_any(self, *names):
        selected = tuple(map(_name, names))
        with self._lock:
            return any(name in self._callbacks for name in selected)

    def resolve_many(self, *names):
        selected = tuple(dict.fromkeys(map(_name, names)))
        with self._lock:
            return {name: self._callbacks[name] for name in selected}

    def replace_many(self, callbacks):
        if not isinstance(callbacks, Mapping) or len(callbacks) > 100 or any(not callable(fn) for fn in callbacks.values()):
            raise ValueError("Invalid macro mapping")
        selected = tuple(map(_name, callbacks))
        with self._lock:
            if any(name not in self._callbacks for name in selected):
                raise KeyError("Unknown macro")
            self._callbacks.update(callbacks)
        return self

    def compare_and_forget(self, name, expected):
        name = _name(name)
        if not callable(expected):
            raise TypeError("Expected callback")
        with self._lock:
            if self._callbacks.get(name) is not expected:
                return False
            del self._callbacks[name]
            return True

    def excluding(self, *names):
        excluded = set(map(_name, names))
        result = Macros()
        result._callbacks.update({k: v for k, v in self.snapshot().items() if k not in excluded})
        return result

    def signature(self, name):
        from inspect import signature
        return signature(self.resolve(name))

    def bind_arguments(self, name, *args, **kwargs):
        return self.signature(name).bind(*args, **kwargs)

    def call_if_registered(self, name, *args, default=None, **kwargs):
        from .orm_tools import sync_call
        with self._lock:
            callback = self._callbacks.get(_name(name))
        return default if callback is None else sync_call(callback, *args, **kwargs)

    def difference(self, other):
        if not isinstance(other, Macros):
            raise TypeError("Expected macro registry")
        before, after = self.snapshot(), other.snapshot()
        return {"added": tuple(k for k in after if k not in before),
                "removed": tuple(k for k in before if k not in after),
                "changed": tuple(k for k in before if k in after and before[k] is not after[k])}

    def require(self,*names):
        return self.resolve_many(*names)

    def names_under(self,prefix):
        if not isinstance(prefix,str) or not prefix: raise ValueError("Invalid prefix")
        return tuple(n for n in self.names() if n.startswith(prefix))

    def invoke_pipeline(self,names,value):
        from .orm_tools import sync_call
        if not isinstance(names,(list,tuple)) or not 1<=len(names)<=100: raise ValueError("Invalid pipeline")
        callbacks=self.resolve_many(*names)
        for name in names: value=sync_call(callbacks[name],value)
        return value

    async def invoke_pipeline_async(self,names,value):
        from inspect import isawaitable
        if not isinstance(names,(list,tuple)) or not 1<=len(names)<=100: raise ValueError("Invalid pipeline")
        callbacks=self.resolve_many(*names)
        for name in names:
            value=callbacks[name](value)
            if isawaitable(value): value=await value
        return value

    def invoke_many(self,arguments):
        from .orm_tools import sync_call
        if not isinstance(arguments,Mapping) or len(arguments)>100: raise ValueError("Invalid invocation mapping")
        callbacks=self.resolve_many(*arguments)
        if any(not isinstance(v,(tuple,list)) for v in arguments.values()): raise ValueError("Expected positional arguments")
        return {n:sync_call(callbacks[n],*args) for n,args in arguments.items()}

    async def invoke_many_async(self,arguments):
        from inspect import isawaitable
        if not isinstance(arguments,Mapping) or len(arguments)>100: raise ValueError("Invalid invocation mapping")
        callbacks=self.resolve_many(*arguments)
        if any(not isinstance(v,(tuple,list)) for v in arguments.values()): raise ValueError("Expected positional arguments")
        result={}
        for n,args in arguments.items():
            value=callbacks[n](*args)
            result[n]=await value if isawaitable(value) else value
        return result

    def alias(self,name,target):
        with self._lock: self.register(name,self.resolve(target))
        return self

    def rename_many(self,names):
        if not isinstance(names,Mapping) or len(names)>100: raise ValueError("Invalid rename mapping")
        for old,new in names.items(): _name(old); _name(new)
        with self._lock:
            if not names.keys()<=self._callbacks.keys(): raise KeyError("Unknown macro")
            result={names.get(k,k):v for k,v in self._callbacks.items()}
            if len(result)!=len(self._callbacks): raise ValueError("Duplicate macro")
            self._callbacks=result
        return self

    def restore(self,snapshot):
        if not isinstance(snapshot,Mapping) or any(not callable(v) for v in snapshot.values()): raise ValueError("Invalid snapshot")
        for name in snapshot: _name(name)
        with self._lock: self._callbacks=dict(snapshot)
        return self

    def callable_report(self):
        from inspect import iscoroutinefunction
        return {n:{"async":iscoroutinefunction(fn)} for n,fn in self.snapshot().items()}
