"""Typed input access after parsing an untrusted JSON object."""
from collections.abc import Mapping
from copy import deepcopy
import math

class RequestInput:
    def __init__(self,values):
        if not isinstance(values,Mapping) or len(values)>1000 or any(not isinstance(k,str) or not k for k in values):
            raise ValueError('Expected named input object')
        self._values=deepcopy(dict(values))

    def all(self):
        return deepcopy(self._values)

    def input(self,key,default=None):
        return deepcopy(self._values.get(key,default))

    def has(self,key):
        return key in self._values

    def filled(self,key):
        value=self._values.get(key)
        return value is not None and (bool(value.strip()) if isinstance(value,str) else bool(value) if isinstance(value,(list,dict)) else True)

    def only(self,*keys):
        return {key:self.input(key) for key in keys if self.has(key)}

    def except_keys(self,*keys):
        return {k:deepcopy(v) for k,v in self._values.items() if k not in keys}

    def string(self,key,default=''):
        value=self.input(key,default)
        if not isinstance(value,str): raise ValueError('Expected string input')
        return value

    def integer(self,key,default=0):
        from .attribute_casts import integer
        return integer(self.input(key,default))

    def boolean(self,key,default=False):
        value=self.input(key,default)
        if type(value) is bool: return value
        if type(value) is int and value in (0,1): return bool(value)
        if isinstance(value,str) and value.lower() in ('true','false','1','0','yes','no','on','off'):
            return value.lower() in ('true','1','yes','on')
        raise ValueError('Expected boolean input')

    def array(self,key,default=None):
        value=self.input(key,[] if default is None else default)
        if not isinstance(value,list): raise ValueError('Expected array input')
        return value
