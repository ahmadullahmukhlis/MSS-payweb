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

    def counter_key(self,key):
        if not isinstance(key,str) or not 1<=len(key)<=150:raise ValueError("Invalid counter")
        return "counter:"+hashlib.sha256(key.encode()).hexdigest()

    def value(self,key):
        value=self.cache.get(self.counter_key(key),0)
        if type(value) is not int:raise ValueError("Invalid stored counter")
        return value

    def mutate(self,key,transform):
        if not callable(transform):raise TypeError("Transform required")
        name=self.counter_key(key);token=self.leases.acquire(name,self.lease_seconds)
        if token is None:raise RuntimeError("Counter busy")
        try:
            old=self.value(key);new=transform(old)
            if type(new) is not int:raise ValueError("Invalid counter value")
            self.cache.put(name,new,self.ttl)
            return new
        finally:self.leases.release(name,token)

    def decrement(self,key,amount=1):
        if type(amount) is not int or amount<0:raise ValueError("Invalid amount")
        return self.increment(key,-amount)

    def reset(self,key,value=0):
        if type(value) is not int:raise ValueError("Invalid value")
        return self.mutate(key,lambda _:value)

    def increment_bounded(self,key,amount,*,minimum,maximum):
        if any(type(v) is not int for v in (amount,minimum,maximum)) or minimum>maximum:raise ValueError("Invalid bounds")
        def change(old):
            new=old+amount
            if not minimum<=new<=maximum:raise ValueError("Counter outside bounds")
            return new
        return self.mutate(key,change)

    def compare_and_set(self,key,expected,replacement):
        if type(expected) is not int or type(replacement) is not int:raise ValueError("Invalid comparison")
        name=self.counter_key(key);token=self.leases.acquire(name,self.lease_seconds)
        if token is None:raise RuntimeError("Counter busy")
        try:
            if self.value(key)!=expected:return False
            self.cache.put(name,replacement,self.ttl);return True
        finally:self.leases.release(name,token)

    def values(self,keys):
        if not isinstance(keys,(list,tuple)) or len(keys)>500:raise ValueError("Invalid selection")
        return {k:self.value(k) for k in keys}

    def with_lifetimes(self,*,ttl,lease_seconds):
        return LeasedCounter(self.cache,self.leases,ttl=ttl,lease_seconds=lease_seconds)

    def require_value(self,key,expected):
        if type(expected) is not int or self.value(key)!=expected:raise ValueError("Unexpected counter value")
        return expected

    def bounded_value(self,key):
        v=self.value(key)
        if not self.minimum<=v<=self.maximum: raise ValueError("Invalid stored counter")
        return v

    def bounded_mutate(self,key,transform):
        from .orm_tools import sync_call
        if not callable(transform): raise TypeError("Expected transform")
        name=self.counter_key(key);token=self.leases.acquire(name,self.lease_seconds)
        if token is None: raise RuntimeError("Counter busy")
        try:
            old=self.bounded_value(key);new=sync_call(transform,old)
            if type(new) is not int or not self.minimum<=new<=self.maximum: raise ValueError("Counter outside bounds")
            self.cache.put(name,new,self.ttl)
            return new
        finally:self.leases.release(name,token)

    def bounded_reset(self,key,value=0):
        return self.bounded_mutate(key,lambda _:value)

    def bounded_compare_set(self,key,expected,replacement):
        if type(expected) is not int or type(replacement) is not int or not self.minimum<=replacement<=self.maximum: raise ValueError("Invalid comparison")
        name=self.counter_key(key);token=self.leases.acquire(name,self.lease_seconds)
        if token is None: raise RuntimeError("Counter busy")
        try:
            if self.bounded_value(key)!=expected:return False
            self.cache.put(name,replacement,self.ttl);return True
        finally:self.leases.release(name,token)

    def bounded_clamp_add(self,key,amount):
        if type(amount) is not int: raise ValueError("Invalid amount")
        return self.bounded_mutate(key,lambda n:max(self.minimum,min(self.maximum,n+amount)))

    def bounded_capacity(self,key):
        n=self.bounded_value(key)
        return {"value":n,"increase":self.maximum-n,"decrease":n-self.minimum}

    def bounded_values(self,keys):
        if not isinstance(keys,(list,tuple)) or len(keys)>500: raise ValueError("Invalid selection")
        return {k:self.bounded_value(k) for k in keys}

    def bounded_total(self,keys):
        return sum(self.bounded_values(keys).values())

    def bounded_report(self,keys):
        rows=self.bounded_values(keys)
        return {"values":rows,"total":sum(rows.values()),"at_minimum":tuple(k for k,v in rows.items() if v==self.minimum),"at_maximum":tuple(k for k,v in rows.items() if v==self.maximum)}

    def bounded_with_lifetimes(self,*,ttl,lease_seconds):
        return LeasedCounter(self.cache,self.leases,ttl=ttl,lease_seconds=lease_seconds,minimum=self.minimum,maximum=self.maximum)
