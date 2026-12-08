import hashlib
class NamespacedCache:
    def __init__(self,cache,namespace):
        if not isinstance(namespace,str) or not namespace or len(namespace)>128:raise ValueError("Invalid namespace")
        self.cache=cache
        self.prefix="ns:"+hashlib.sha256(namespace.encode()).hexdigest()+":"
    def key(self,key):
        if not isinstance(key,str) or not key or len(key)>1024:raise ValueError("Invalid key")
        return self.prefix+hashlib.sha256(key.encode()).hexdigest()
    def get(self,key,default=None):return self.cache.get(self.key(key),default)
    def put(self,key,value,ttl=60):return self.cache.put(self.key(key),value,ttl)
    def forget(self,key):return self.cache.forget(self.key(key))
