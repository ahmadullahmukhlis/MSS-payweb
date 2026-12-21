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

    def encode(self,value):
        encoded=json.dumps(value,allow_nan=False,separators=(",",":"))
        if len(encoded.encode("utf-8"))>self.max_bytes:raise ValueError("Value exceeds limit")
        return encoded

    def decode_strict(self,raw):
        from .validation_catalog import _strict_json
        if not isinstance(raw,str) or len(raw.encode("utf-8"))>self.max_bytes:raise ValueError("Invalid cached value")
        return _strict_json(raw)

    def get_strict(self,key,default=None):
        raw=self.cache.get(key)
        return default if raw is None else self.decode_strict(raw)

    def get_object(self,key):
        value=self.get_strict(key)
        if not isinstance(value,dict):raise ValueError("Expected object")
        return value

    def get_array(self,key):
        value=self.get_strict(key)
        if not isinstance(value,list):raise ValueError("Expected array")
        return value

    def contains(self,key):
        return self.cache.get(key) is not None

    def get_many(self,keys,default=None):
        if not isinstance(keys,(list,tuple)) or len(keys)>100 or any(not isinstance(k,str) or not k for k in keys) or len(set(keys))!=len(keys):raise ValueError("Invalid keys")
        return {key:self.get_strict(key,default) for key in keys}

    def put_many(self,values,ttl=60):
        if not isinstance(values,dict) or len(values)>100 or any(not isinstance(k,str) or not k for k in values) or type(ttl) is not int or ttl<1:raise ValueError("Invalid batch")
        encoded={key:self.encode(value) for key,value in values.items()}
        return {key:self.cache.put(key,value,ttl) for key,value in encoded.items()}

    def encoded_size(self,key):
        raw=self.cache.get(key)
        if raw is None:return None
        self.decode_strict(raw)
        return len(raw.encode("utf-8"))

    def forget_many(self,keys):
        if not isinstance(keys,(list,tuple)) or len(keys)>100 or any(not isinstance(k,str) or not k for k in keys) or len(set(keys))!=len(keys):raise ValueError("Invalid keys")
        return {key:self.forget(key) for key in keys}

    def get_field(self,key,field,default=None):
        if not isinstance(field,str): raise TypeError('Expected field')
        return self.get_object(key).get(field,default)

    def require_field(self,key,field):
        return self.get_object(key)[field]

    def get_index(self,key,index):
        if type(index) is not int: raise TypeError('Expected index')
        return self.get_array(key)[index]

    def put_object(self,key,value,ttl=60):
        if not isinstance(value,dict): raise ValueError('Expected object')
        return self.put(key,value,ttl)

    def put_array(self,key,value,ttl=60):
        if not isinstance(value,list): raise ValueError('Expected array')
        return self.put(key,value,ttl)

    def digest(self,key):
        import hashlib
        from .json_serialization import json_digest
        if not self.contains(key): raise KeyError(key)
        return json_digest(self.get(key))

    def matches(self,key,expected):
        from .json_serialization import json_digest
        return self.contains(key) and self.digest(key)==json_digest(expected)

    def select_fields(self,key,fields):
        if not isinstance(fields,(tuple,list)) or len(fields)>1000 or any(not isinstance(f,str) for f in fields): raise ValueError('Invalid field selection')
        value=self.get_object(key)
        return {f:value[f] for f in fields if f in value}

    def copy(self,key,target,*,ttl=60):
        if not self.contains(key): raise KeyError(key)
        return self.put(target,self.get(key),ttl)

    def with_budget(self,max_bytes):
        return JsonCache(self.cache,max_bytes=max_bytes)

    def object_keys(self,key):
        return tuple(self.get_object(key))

    def object_has(self,key,field):
        if not isinstance(field,str): raise TypeError('Expected field')
        return field in self.get_object(key)

    def object_missing(self,key,fields):
        if not isinstance(fields,(tuple,list)) or len(fields)>1000 or any(not isinstance(v,str) for v in fields): raise ValueError('Invalid fields')
        row=self.get_object(key)
        return tuple(v for v in dict.fromkeys(fields) if v not in row)

    def array_length(self,key):
        return len(self.get_array(key))

    def array_slice(self,key,start,stop):
        if type(start) is not int or type(stop) is not int or not 0<=start<=stop<=10000: raise ValueError('Invalid slice')
        return self.get_array(key)[start:stop]

    def document_report(self,key):
        if not self.contains(key): return {'found':False,'bytes':None,'type':None}
        value=self.get(key)
        return {'found':True,'bytes':self.encoded_size(key),'type':type(value).__name__}

    def present_keys(self,keys):
        if not isinstance(keys,(tuple,list)) or len(keys)>100 or any(not isinstance(k,str) or not k for k in keys): raise ValueError('Invalid keys')
        return tuple(k for k in dict.fromkeys(keys) if self.contains(k))

    def require_many(self,keys):
        present=self.present_keys(keys)
        if set(present)!=set(keys): raise KeyError('Cache value missing')
        return self.get_many(list(present))

    def size_inventory(self,keys):
        if not isinstance(keys,(tuple,list)) or len(keys)>100 or any(not isinstance(k,str) or not k for k in keys): raise ValueError('Invalid keys')
        return {k:self.encoded_size(k) for k in dict.fromkeys(keys)}

    def validate_document(self,key,predicate):
        from .orm_tools import sync_call
        if not callable(predicate): raise TypeError('Expected predicate')
        if not self.contains(key): raise KeyError(key)
        value=self.get(key)
        if sync_call(predicate,value) is not True: raise ValueError('Document rejected')
        return value
