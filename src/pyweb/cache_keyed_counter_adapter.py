import hashlib

class LeasedCounter:
    def __init__(self,cache,leases,*,ttl=60,lease_seconds=10,minimum=-(2**63),maximum=2**63-1):
        if type(ttl) is not int or not 1<=ttl<=2**31-1 or type(lease_seconds) is not int or not 1<=lease_seconds<=2**31-1 or type(minimum) is not int or type(maximum) is not int or not -(2**63)<=minimum<=0<=maximum<2**63:raise ValueError("Invalid counter policy")
        self.cache,self.leases,self.ttl,self.lease_seconds=cache,leases,ttl,lease_seconds
        self.minimum,self.maximum=minimum,maximum
    def increment(self,key,amount=1):
        if not isinstance(key,str) or not key or len(key)>150 or type(amount) is not int or not -(2**63)<=amount<2**63:raise ValueError("Invalid counter")
        name="counter:"+hashlib.sha256(key.encode()).hexdigest()
        token=self.leases.acquire(name,self.lease_seconds)
        if token is None:raise RuntimeError("Counter busy")
        try:
            current=self.cache.get(name,0)
            if type(current) is not int or not self.minimum<=current<=self.maximum:raise ValueError("Invalid stored counter")
            value=current+amount
            if not self.minimum<=value<=self.maximum:raise OverflowError("Counter bound exceeded")
            self.cache.put(name,value,self.ttl)
            return value
        finally:self.leases.release(name,token)
