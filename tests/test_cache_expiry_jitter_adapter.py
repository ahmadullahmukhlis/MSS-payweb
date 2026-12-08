from pyweb.cache_expiry_jitter_adapter import JitteredCache
def test_jitter():
    class Cache:
        def put(self,k,v,ttl):return ttl
    cache=JitteredCache(Cache(),spread=10,randbelow=lambda n:n-1)
    assert cache.put("a",1,60)==50
    assert cache.put("a",1,3)==1
