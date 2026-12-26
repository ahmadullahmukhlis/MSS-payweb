import pytest
from pyweb.cache_explicit_negative_lookup import NegativeLookup

class Cache:
    def __init__(self):self.data={}
    def get(self,key):return self.data.get(key)
    def put(self,key,value,ttl):self.data[key]=value
    def forget(self,key):self.data.pop(key,None)

def test_malformed_envelope():
    backend=Cache()
    backend.data["x"]={"kind":"negative-lookup-v1","value":None,"extra":1}
    lookup=NegativeLookup(backend)
    assert lookup.cached_state("x")=={"state":"absent"}
    assert lookup.lookup("x",lambda:42)==42
    assert lookup.is_positive("x")

def test_async_loader_rejected():
    lookup=NegativeLookup(Cache())
    async def load():return 1
    with pytest.raises(TypeError):lookup.lookup("x",load)
    with pytest.raises(TypeError):lookup.refresh("x",load)
    assert lookup.cached_state("x")=={"state":"absent"}
