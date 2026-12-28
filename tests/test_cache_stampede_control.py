from pyweb.cache_stampede_control import CachedLoader
from pyweb.services import Cache
import pytest

class Lease:
    def __init__(self): self.released=[]
    def acquire(self,key,ttl): return "owner"
    def release(self,key,owner): self.released.append((key,owner))

def test_cached_none():
    lease=Lease()
    loader=CachedLoader(Cache(),lease)
    assert loader.get("x",lambda:None) is None
    assert loader.get("x",lambda:1) is None
    assert lease.released==[(loader.lock_key("x"),"owner")]

def test_validation():
    with pytest.raises(TypeError,match="Invalid cache or lease backend"):
        CachedLoader(None,None)
    lease=Lease()
    loader=CachedLoader(Cache(),lease)
    with pytest.raises(ValueError):
        loader.get("",lambda:1)
    assert lease.released==[]

def test_lock_key_namespaces_are_distinct():
    a=CachedLoader(Cache(),Lease(),namespace="a")
    b=CachedLoader(Cache(),Lease(),namespace="a:b")
    assert a.lock_key("b:c")!=b.lock_key("c")
    assert a.lock_key("b:c")==a.lock_key("b:c")

