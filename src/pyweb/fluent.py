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
