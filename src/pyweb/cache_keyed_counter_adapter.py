import hashlib

class LeasedCounter:
    def __init__(self,cache,leases,*,ttl=60,lease_seconds=10):
        if type(ttl) is not int or ttl<1 or type(lease_seconds) is not int or lease_seconds<1:raise ValueError("Invalid lifetime")
        self.cache,self.leases,self.ttl,self.lease_seconds=cache,leases,ttl,lease_seconds
    def increment(self,key,amount=1):
        if not isinstance(key,str) or not key or len(key)>150 or type(amount) is not int:raise ValueError("Invalid counter")
        name="counter:"+hashlib.sha256(key.encode()).hexdigest()
        token=self.leases.acquire(name,self.lease_seconds)
        if token is None:raise RuntimeError("Counter busy")
        try:
            current=self.cache.get(name,0)
            if type(current) is not int:raise ValueError("Invalid stored counter")
            value=current+amount
            self.cache.put(name,value,self.ttl)
            return value
        finally:self.leases.release(name,token)
