"""Trusted view composers with explicit template names and detached shared data."""
from collections.abc import Mapping
from copy import deepcopy
from threading import RLock
import re

def _view(name):
    if not isinstance(name,str) or not 1<=len(name)<=256 or not name.endswith('.html') or any(not re.fullmatch(r'[A-Za-z0-9_.-]+',p) or p in ('.','..') for p in name.split('/')):
        raise ValueError('Invalid view name')
    return name

def _data(values):
    if not isinstance(values,Mapping) or len(values)>100 or any(not isinstance(k,str) or not k.isidentifier() or k.startswith('_') or k=='name' for k in values):
        raise ValueError('Invalid view data')
    return dict(values)

class ViewComposers:
    def __init__(self,views):
        if not callable(getattr(views,'render',None)): raise TypeError('Expected view renderer')
        self.views=views
        self._shared={}
        self._composers={}
        self._lock=RLock()

    def share(self,key,value):
        return self.share_many({key:value})

    def share_many(self,values):
        values=deepcopy(_data(values))
        with self._lock: self._shared.update(values)
        return self

    def shared(self):
        with self._lock: return deepcopy(self._shared)

    def forget_shared(self,key):
        with self._lock:
            if key not in self._shared: return False
            del self._shared[key]
            return True

    def composer(self,name,callback):
        if name!='*': _view(name)
        if not callable(callback): raise TypeError('Expected composer callback')
        with self._lock: self._composers.setdefault(name,[]).append(callback)
        return self

    def forget_composers(self,name):
        if name!='*': _view(name)
        with self._lock: return len(self._composers.pop(name,()))

    def composer_names(self):
        with self._lock: return tuple(self._composers)

    def context(self,name,values=None):
        from .orm_tools import sync_call
        _view(name)
        explicit=_data({} if values is None else values)
        with self._lock:
            data=self.shared()
            callbacks=tuple(self._composers.get('*',()))+tuple(self._composers.get(name,()))
        for callback in callbacks:
            data.update(_data(sync_call(callback,name,{**data,**explicit})))
        return {**data,**explicit}

    def render(self,name,**values):
        return self.views.render(_view(name),**self.context(name,values))

    def clear(self):
        with self._lock:
            self._shared.clear()
            self._composers.clear()
