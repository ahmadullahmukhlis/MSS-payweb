import base64
import zlib
import pytest
from pyweb.cache_compressed_json import CompressedJsonCache


class Cache:
    def __init__(self):
        self.data={}
    def put(self,key,value,ttl):
        self.data[key]=value
        self.ttl=ttl
    def get(self,key):
        return self.data.get(key)
    def forget(self,key):
        return self.data.pop(key,None) is not None


def test_compression_and_small_values():
    backend=Cache()
    cache=CompressedJsonCache(backend,threshold=16)
    cache.put("a",{"message":"سلام"*1000},ttl=30)
    assert backend.data["a"].startswith("pwc1:zlib:")
    assert cache.get("a")=={"message":"سلام"*1000}
    assert backend.ttl==30
    cache.put("null",None)
    assert backend.data["null"].startswith("pwc1:raw:")
    assert cache.get("null","missing") is None
    assert cache.get("absent","missing")=="missing"
    assert cache.forget("a")


def encoded(data):
    return "pwc1:zlib:"+base64.b64encode(data).decode()


@pytest.mark.parametrize("raw",[zlib.compress(b'"'+b"x"*2000+b'"'),zlib.compress(b"1")+b"tail",
                                zlib.compress(b"1")[:-1],zlib.compress(b'{"a":1,"a":2}')])
def test_invalid_compressed_stream(raw):
    cache=CompressedJsonCache(Cache(),max_bytes=100,threshold=10)
    with pytest.raises(ValueError):
        cache.decode(encoded(raw))


def test_admission_budget():
    cache=CompressedJsonCache(Cache(),max_bytes=100,threshold=10,max_encoded=30)
    with pytest.raises(ValueError):
        cache.put("a","x"*101)
    with pytest.raises(ValueError):
        cache.put("a","0123456789abcdefghijklmnop")
    with pytest.raises(ValueError):
        cache.put("a",1,ttl=True)
    with pytest.raises(ValueError):
        cache.decode("pwc1:raw:@@@")
