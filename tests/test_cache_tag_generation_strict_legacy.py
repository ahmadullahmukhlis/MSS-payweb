import pytest
from pyweb.cache_tag_generation import TaggedCache

class Backend:
    def __init__(self):self.rows={}
    def get(self,k,default=None):return self.rows.get(k,default)
    def put(self,k,v,ttl):self.rows[k]=v

def test_corrupt_generation():
    backend=Backend()
    cache=TaggedCache(backend)
    key=cache._key(["tag","users"])
    backend.rows[key]="invalid"
    with pytest.raises(ValueError):cache.get(["users"],"a")
    with pytest.raises(ValueError):cache.put(["users"],"a",1)
    assert backend.rows=={key:"invalid"}
    cache.invalidate("users")
    cache.put(["users"],"a",1)
    assert cache.get(["users"],"a")==1
