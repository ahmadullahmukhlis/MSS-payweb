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

    def has_shared(self,key):
        with self._lock: return key in self._shared

    def shared_keys(self):
        with self._lock: return tuple(self._shared)

    def shared_value(self,key,default=None):
        with self._lock: return deepcopy(self._shared.get(key,default))

    def forget_shared_many(self,keys):
        if not isinstance(keys,(tuple,list)) or len(keys)>100 or any(not isinstance(k,str) for k in keys): raise ValueError('Invalid shared keys')
        with self._lock: return sum(self.forget_shared(k) for k in dict.fromkeys(keys))

    def composer_count(self,name):
        if name!='*': _view(name)
        with self._lock: return len(self._composers.get(name,()))

    def has_composer(self,name,callback=None):
        if name!='*': _view(name)
        with self._lock:
            entries=self._composers.get(name,())
            return bool(entries) if callback is None else any(x is callback for x in entries)

    def remove_composer(self,name,callback):
        if name!='*': _view(name)
        with self._lock:
            entries=self._composers.get(name,[])
            for i,entry in enumerate(entries):
                if entry is callback:
                    del entries[i]
                    if not entries: self._composers.pop(name,None)
                    return True
            return False

    def composer_many(self,names,callback):
        if not isinstance(names,(tuple,list)) or len(names)>100 or not callable(callback): raise ValueError('Invalid composer registration')
        checked=tuple(name if name=='*' else _view(name) for name in names)
        if len(set(checked))!=len(checked): raise ValueError('Duplicate view names')
        with self._lock:
            for name in checked: self.composer(name,callback)
        return self

    def composer_catalog(self):
        with self._lock: return {name:len(items) for name,items in self._composers.items()}

    def clear_composers(self):
        with self._lock:
            count=sum(map(len,self._composers.values()))
            self._composers.clear()
            return count

    def share_if_missing(self,key,value):
        data=deepcopy(_data({key:value}))
        with self._lock:
            if key in self._shared: return False
            self._shared.update(data)
            return True

    def replace_shared(self,values):
        data=deepcopy(_data(values))
        with self._lock: self._shared=data
        return self

    def pull_shared(self,key,default=None):
        with self._lock: return deepcopy(self._shared.pop(key,default))

    def clear_shared(self):
        with self._lock:
            count=len(self._shared)
            self._shared.clear()
            return count

    def shared_only(self,*keys):
        with self._lock: return deepcopy({key:self._shared[key] for key in keys if key in self._shared})

    def shared_except(self,*keys):
        with self._lock: return deepcopy({key:value for key,value in self._shared.items() if key not in keys})

    def composer_if_missing(self,name,callback):
        if name!='*': _view(name)
        if not callable(callback): raise TypeError('Expected callback')
        with self._lock:
            if self.has_composer(name,callback): return False
            self.composer(name,callback)
            return True

    def effective_composer_count(self,name):
        _view(name)
        with self._lock: return len(self._composers.get('*',()))+len(self._composers.get(name,()))

    def render_many(self,items):
        if not isinstance(items,(list,tuple)) or len(items)>100: raise ValueError('Invalid view batch')
        checked=[(_view(name),_data(data)) for name,data in items]
        return tuple(self.render(name,**data) for name,data in checked)

    def context_only(self,name,keys,values=None):
        if not isinstance(keys,(list,tuple)) or len(keys)>100 or any(not isinstance(k,str) for k in keys): raise ValueError('Invalid view projection')
        data=self.context(name,values)
        return {key:data[key] for key in keys if key in data}
