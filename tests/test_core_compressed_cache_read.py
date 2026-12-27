import pytest
from pyweb.cache_compressed_json import CompressedJsonCache
class Backend:
    def __init__(self):self.data={}
    def get(self,k):return self.data.get(k)
    def put(self,k,v,ttl):self.data[k]=v
    def forget(self,k):return self.data.pop(k,None) is not None
def test_has():
    c=CompressedJsonCache(Backend());c.put("a",None);assert c.has("a") and not c.has("b")
def test_many():
    c=CompressedJsonCache(Backend());c.put("a",None);assert c.get_many(["a","b"])=={"a":None}
    with pytest.raises(ValueError):c.get_many(["a"],maximum_total=1)
def test_forget():
    c=CompressedJsonCache(Backend());c.put("a",1);assert c.forget_many(["a","b"])=={"a":True,"b":False}
def test_inspect():
    c=CompressedJsonCache(Backend());c.put("a",1);assert c.inspect("a")["decoded_bytes"]==1
def test_remember():
    c=CompressedJsonCache(Backend());assert c.remember("a",lambda:None) is None
    assert c.remember("a",lambda:pytest.fail("loaded")) is None
