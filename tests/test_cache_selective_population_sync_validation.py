import pytest
from pyweb.cache_selective_population import selective_population

class Cache:
    def __init__(self):self.rows={}
    def get(self,key,default=None):return self.rows.get(key,default)
    def put(self,key,value,ttl):self.rows[key]=value

def test_preflight():
    cache=Cache()
    async def loader(keys):return {"a":1}
    with pytest.raises(TypeError):selective_population(cache,["a"],loader,lambda *args:60)
    with pytest.raises(ValueError):selective_population(cache,"a",lambda keys:{"a":1},lambda *args:60)
    assert cache.rows=={}

def test_loader_snapshot():
    cache=Cache()
    loaded={"a":1,"b":2}
    def policy(key,value):
        loaded["b"]=99
        return 60
    result=selective_population(cache,["a","b"],lambda keys:loaded,policy)
    assert result.values==cache.rows=={"a":1,"b":2}
