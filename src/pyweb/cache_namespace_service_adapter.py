import hashlib
class NamespacedCache:
    def __init__(self,cache,namespace):
        if not isinstance(namespace,str) or not namespace or len(namespace)>128 or any(ord(c)<32 or ord(c)==127 for c in namespace):raise ValueError("Invalid namespace")
        self.cache=cache
        self.prefix="ns:"+hashlib.sha256(namespace.encode()).hexdigest()+":"
    def key(self,key):
        if not isinstance(key,str) or not key or len(key)>1024:raise ValueError("Invalid key")
        return self.prefix+hashlib.sha256(key.encode()).hexdigest()
    def child(self,namespace):
        if not isinstance(namespace,str) or not 1<=len(namespace)<=128 or any(ord(c)<32 or ord(c)==127 for c in namespace):raise ValueError("Invalid child namespace")
        result=NamespacedCache(self.cache,namespace)
        result.prefix="ns:"+hashlib.sha256((self.prefix+namespace).encode()).hexdigest()+":"
        return result
    def get(self,key,default=None):return self.cache.get(self.key(key),default)
    def put(self,key,value,ttl=60):
        if type(ttl) is not int or not 1<=ttl<=2**31-1:raise ValueError("Invalid TTL")
        return self.cache.put(self.key(key),value,ttl)
    def forget(self,key):return self.cache.forget(self.key(key))
