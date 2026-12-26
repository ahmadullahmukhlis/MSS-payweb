import pytest
from pyweb.cache_namespace_service_adapter import NamespacedCache,namespace_authorized_many

class Backend:
    def __init__(self):self.data={};self.reads=0
    def put(self,key,value,ttl):self.data[key]=value
    def get(self,key,default=None):
        self.reads+=1
        return self.data.get(key,default)

def test_preflight():
    backend=Backend()
    cache=NamespacedCache(backend,"tenant")
    rules={"a":lambda value:value is None,"b":lambda value:True}
    cache.put("a",None)
    with pytest.raises(PermissionError):
        namespace_authorized_many(cache,rules,["a","b"],actor="owner",authorize=lambda a,k:k=="a")
    assert backend.reads==0
    assert namespace_authorized_many(cache,rules,["a","b"],actor="owner",authorize=lambda *args:True)=={"values":{"a":None},"missing":("b",)}
