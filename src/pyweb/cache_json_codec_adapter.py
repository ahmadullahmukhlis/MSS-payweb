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
