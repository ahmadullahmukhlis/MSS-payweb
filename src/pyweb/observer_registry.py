"""Trusted bootstrap registry for SQLAlchemy model lifecycle observers."""
from contextlib import contextmanager
from threading import RLock
from inspect import iscoroutinefunction
from sqlalchemy import inspect
from .database import Model
from .model_tools import observe
import re

_PHASES=tuple(f'{phase}_{operation}' for phase in ('before','after') for operation in ('insert','update','delete'))

def _name(name):
    if not isinstance(name,str) or not re.fullmatch(r'[A-Za-z][A-Za-z0-9_.-]{0,79}',name): raise ValueError('Invalid observer name')
    return name

class ObserverRegistry:
    """Register and remove only outside active flushes."""
    def __init__(self):
        self._entries={}
        self._lock=RLock()

    def register(self,name,model,observer):
        name=_name(name)
        if not isinstance(model,type) or not issubclass(model,Model) or inspect(model,raiseerr=False) is None:
            raise TypeError('Expected mapped model')
        callbacks=tuple(phase for phase in _PHASES if getattr(observer,phase,None) is not None)
        if not callbacks or any(not callable(getattr(observer,phase)) or iscoroutinefunction(getattr(observer,phase)) for phase in callbacks):
            raise TypeError('Expected synchronous lifecycle callbacks')
        with self._lock:
            if name in self._entries: raise ValueError('Duplicate observer')
            remover=observe(model,observer)
            self._entries[name]=(model,callbacks,remover)
        return self

    def register_if_missing(self,name,model,observer):
        with self._lock:
            if self.has(name): return False
            self.register(name,model,observer)
            return True

    def has(self,name):
        with self._lock: return _name(name) in self._entries

    def names(self):
        with self._lock: return tuple(self._entries)

    def names_for(self,model):
        with self._lock: return tuple(name for name,(m,_,_) in self._entries.items() if m is model)

    def count(self):
        with self._lock: return len(self._entries)

    def remove(self,name):
        with self._lock:
            name=_name(name)
            if name not in self._entries: return False
            self._entries[name][2]()
            del self._entries[name]
            return True

    def clear(self):
        with self._lock:
            return sum(self.remove(name) for name in tuple(self._entries))

    def catalog(self):
        with self._lock: return {name:{'model':model.__name__,'callbacks':phases} for name,(model,phases,_) in self._entries.items()}

    @contextmanager
    def using(self,name,model,observer):
        self.register(name,model,observer)
        try: yield self
        finally: self.remove(name)
