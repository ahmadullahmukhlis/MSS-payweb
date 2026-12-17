import json
class JsonCache:
    def __init__(self,cache,*,max_bytes=65536):
        if type(max_bytes) is not int or not 1<=max_bytes<=1048576:raise ValueError("Invalid limit")
        self.cache,self.max_bytes=cache,max_bytes
    def put(self,key,value,ttl=60):
        encoded=json.dumps(value,allow_nan=False,separators=(",",":"))
        if len(encoded.encode())>self.max_bytes:raise ValueError("Value exceeds limit")
        return self.cache.put(key,encoded,ttl)
    def get(self,key,default=None):
        raw=self.cache.get(key)
        if raw is None:return default
        if not isinstance(raw,str) or len(raw.encode())>self.max_bytes:raise ValueError("Invalid cached value")
        return json.loads(raw)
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
