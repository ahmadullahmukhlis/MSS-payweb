import pytest
from pyweb.cache_compressed_json import CompressedJsonCache

class Backend:
    def __init__(self):self.rows={}
    def put(self,k,v,ttl):self.rows[k]=v
    def get(self,k):return self.rows.get(k)
    def forget(self,k):self.rows.pop(k,None)

def test_batch():
    backend=Backend()
    cache=CompressedJsonCache(backend,max_bytes=100,threshold=10)
    with pytest.raises(ValueError):cache.put_many({"a":1,"b":"x"*101})
    assert backend.rows=={}
    with pytest.raises(ValueError):cache.put_many({"a":1},maximum_total=1)
    assert backend.rows=={}
    result=cache.put_many({"a":1,"b":"z"*50})
    assert result["count"]==2 and result["encoded_bytes"]==sum(map(len,backend.rows.values()))
    assert cache.get("a")==1 and cache.get("b")=="z"*50
