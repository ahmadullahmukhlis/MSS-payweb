from pyweb.services import Cache
from pyweb.cache_keyed_counter_adapter import LeasedCounter

def test_counter():
    class Leases:
        def acquire(self,key,ttl):return "token"
        def release(self,key,token):return True
    counter=LeasedCounter(Cache(),Leases())
    assert counter.increment("visits")==1
    assert counter.increment("visits",2)==3
