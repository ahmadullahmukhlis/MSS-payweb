"""Laravel-inspired explicit fluent access to detached application data."""
from collections.abc import Mapping
from copy import deepcopy

class Fluent:
    def __init__(self, values=None):
        if values is not None and (not isinstance(values,Mapping) or any(not isinstance(k,str) or not k for k in values)):
            raise TypeError('Expected named mapping')
        self._values=deepcopy(dict(values or {}))

    def all(self):
        return deepcopy(self._values)

    def get(self,key,default=None):
        return deepcopy(self._values.get(key,default))

    def has(self,key):
        return key in self._values

    def require(self,key):
        if key not in self._values:
            raise KeyError(key)
        return self.get(key)

    def with_value(self,key,value):
        return self.merge({key:value})

    def merge(self,values):
        if not isinstance(values,Mapping):
            raise TypeError('Expected mapping')
        return Fluent({**self._values,**values})

    def without(self,*keys):
        return Fluent({k:v for k,v in self._values.items() if k not in keys})

    def only(self,*keys):
        return Fluent({k:self._values[k] for k in keys if k in self._values})

    def defaults(self,values):
        if not isinstance(values,Mapping):
            raise TypeError('Expected mapping')
        return Fluent({**values,**self._values})

    def when(self,condition,callback,otherwise=None):
        from .orm_tools import sync_call
        if type(condition) is not bool or not callable(callback) or (otherwise is not None and not callable(otherwise)):
            raise TypeError('Invalid fluent condition')
        action=callback if condition else otherwise
        if action is None: return self
        result=sync_call(action,self)
        if not isinstance(result,Fluent): raise TypeError('Expected Fluent result')
        return result

    def keys(self):
        return tuple(self._values)

    def has_all(self,*keys):
        return all(k in self._values for k in keys)

    def has_any(self,*keys):
        return any(k in self._values for k in keys)

    def get_path(self,path,default=None):
        from .collections import data_get
        return deepcopy(data_get(self._values,path,default))

    def has_path(self,path):
        from .collections import data_get
        missing=object()
        return data_get(self._values,path,missing) is not missing

    def map_values(self,fn):
        from .orm_tools import sync_call
        return Fluent({k:sync_call(fn,deepcopy(v)) for k,v in self._values.items()})

    def filter(self,predicate):
        from .orm_tools import sync_call
        return Fluent({k:v for k,v in self._values.items() if sync_call(predicate,k,deepcopy(v)) is True})

    def rename(self,old,new):
        if old not in self._values: raise KeyError(old)
        if new!=old and new in self._values: raise ValueError('Duplicate key')
        return Fluent({new if k==old else k:v for k,v in self._values.items()})

    def unless(self,condition,callback,otherwise=None):
        if type(condition) is not bool: raise TypeError('Expected boolean')
        return self.when(not condition,callback,otherwise)

    def partition(self,predicate):
        from .orm_tools import sync_call
        yes={};no={}
        for k,v in self._values.items():
            match=sync_call(predicate,k,deepcopy(v))
            if type(match) is not bool: raise TypeError('Expected boolean predicate')
            (yes if match else no)[k]=v
        return Fluent(yes),Fluent(no)
