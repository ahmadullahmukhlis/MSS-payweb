from pyweb.cache_bounded_lru import BoundedLRU

def test_lru_peek():
    cache=BoundedLRU(2)
    cache.put("a",1);cache.put("b",2)
    assert cache.peek("a")==1
    assert cache.put("c",3)==("a",1)
    assert cache.snapshot()==(("b",2),("c",3))
    assert cache.clear()==2
