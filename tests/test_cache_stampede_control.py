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
    assert lease.released==[("loader:x","owner")]

def test_validation():
    with pytest.raises(ValueError): CachedLoader(None,None).get("",lambda:1)
