"""Trusted bootstrap registry for SQLAlchemy model lifecycle observers."""
from contextlib import contextmanager
from threading import RLock
from inspect import iscoroutinefunction
from sqlalchemy import inspect
from .database import Model
from .model_tools import observe
import re

_PHASES=tuple(f'{phase}_{operation}' for phase in ('before','after') for operation in ('insert','update','delete','soft_delete','restore'))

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

    def phases_for(self, name):
        with self._lock:
            return self._entries[_name(name)][1]

    def model_for(self, name):
        with self._lock:
            return self._entries[_name(name)][0]

    def names_for_phase(self, phase, *, model=None):
        if phase not in _PHASES:
            raise ValueError("Unknown observer phase")
        with self._lock:
            return tuple(name for name, (m, phases, _) in self._entries.items()
                         if phase in phases and (model is None or m is model))

    def count_for(self, model):
        return len(self.names_for(model))

    def has_phase(self, name, phase):
        if phase not in _PHASES:
            raise ValueError("Unknown observer phase")
        return phase in self.phases_for(name)

    def missing(self, *names):
        checked = tuple(dict.fromkeys(map(_name, names)))
        with self._lock:
            return tuple(name for name in checked if name not in self._entries)

    def remove_many(self, *names):
        checked = tuple(dict.fromkeys(map(_name, names)))
        with self._lock:
            return sum(self.remove(name) for name in checked)

    def remove_for(self, model):
        with self._lock:
            return self.remove_many(*self.names_for(model))

    def phase_counts(self, *, model=None):
        with self._lock:
            return {phase: len(self.names_for_phase(phase, model=model)) for phase in _PHASES}

    @contextmanager
    def using_many(self, entries):
        from itertools import islice
        items = tuple(islice(entries, 101))
        if len(items) > 100:
            raise ValueError("Too many observers")
        added = []
        try:
            for name, model, observer in items:
                self.register(name, model, observer)
                added.append(name)
            yield self
        finally:
            self.remove_many(*reversed(added))

    def require_names(self,*names):
        with self._lock:
            if self.missing(*names): raise LookupError("Unknown observer")
            return tuple(dict.fromkeys(names))

    def models(self):
        with self._lock: return tuple(dict.fromkeys(m for m,_,_ in self._entries.values()))

    def model_counts(self):
        with self._lock: return {m:len(self.names_for(m)) for m in self.models()}

    def phase_catalog(self):
        with self._lock: return {p:self.names_for_phase(p) for p in _PHASES}

    def model_catalog(self,model):
        with self._lock:
            return {n:{"callbacks":self.phases_for(n)} for n in self.names_for(model)}

    def has_model(self,model):
        return bool(self.names_for(model))

    def remove_for_phase(self,phase,*,model=None):
        with self._lock: return self.remove_many(*self.names_for_phase(phase,model=model))

    def register_many(self,entries):
        from itertools import islice
        items=tuple(islice(entries,101))
        if len(items)>100: raise ValueError("Too many observers")
        added=[]
        with self._lock:
            try:
                for name,model,observer in items:
                    self.register(name,model,observer); added.append(name)
            except Exception:
                self.remove_many(*reversed(added)); raise
        return self

    def rename(self,old,new):
        old,new=_name(old),_name(new)
        with self._lock:
            if old not in self._entries: raise KeyError(old)
            if old!=new and new in self._entries: raise ValueError("Duplicate observer")
            self._entries={new if n==old else n:v for n,v in self._entries.items()}
        return self

    def names_under(self,prefix):
        if not isinstance(prefix,str) or not prefix: raise ValueError("Invalid prefix")
        return tuple(n for n in self.names() if n.startswith(prefix))
