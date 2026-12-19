import json
from math import isfinite

def _pairs(items):
    result={}
    for k,v in items:
        if k in result:raise ValueError("Duplicate JSON key")
        result[k]=v
    return result
def _constant(value):raise ValueError("Nonfinite JSON number")
def _validate(value,depth=0):
    if depth>64:raise ValueError("JSON nesting exceeded")
    if isinstance(value,dict):
        for k,v in value.items():
            if not isinstance(k,str):raise ValueError("Expected string keys")
            _validate(v,depth+1)
    elif isinstance(value,(list,tuple)):
        for v in value:_validate(v,depth+1)
    elif type(value) is float and not isfinite(value):raise ValueError("Nonfinite JSON number")

class JsonCache:
    def __init__(self,cache,*,max_bytes=65536):
        if type(max_bytes) is not int or not 1<=max_bytes<=1048576:raise ValueError("Invalid limit")
        self.cache,self.max_bytes=cache,max_bytes
    def put(self,key,value,ttl=60):
        _validate(value)
        encoded=json.dumps(value,allow_nan=False,separators=(",",":"))
        if len(encoded.encode())>self.max_bytes:raise ValueError("Value exceeds limit")
        return self.cache.put(key,encoded,ttl)
    def get(self,key,default=None):
        raw=self.cache.get(key)
        if raw is None:return default
        if not isinstance(raw,str) or len(raw.encode())>self.max_bytes:raise ValueError("Invalid cached value")
        value=json.loads(raw,object_pairs_hook=_pairs,parse_constant=_constant)
        _validate(value)
        return value
    def forget(self,key):return self.cache.forget(key)
