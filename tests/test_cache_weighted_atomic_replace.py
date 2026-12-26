from pyweb.cache_weighted_lru import WeightedLRU

def test_atomic_replace():
    cache = WeightedLRU(max_weight=5,weigh=lambda k,v:len(v))
    old = ["a","b"]
    cache.put("a",old)
    cache.put("b",[1,2,3])
    assert cache.compare_and_replace("a",["a","b"],[1]) == (False,())
    assert cache.compare_and_replace("a",old,[1,2,3]) == (False,())
    assert cache.peek("a") is old
    changed, evicted = cache.compare_and_replace("a",old,[1,2,3],allow_eviction=True)
    assert changed and evicted == (("b",[1,2,3]),)
    assert cache.statistics()["weight"] == 3

def test_missing():
    cache = WeightedLRU(max_weight=5,weigh=lambda k,v:1)
    assert cache.compare_and_replace("missing",None,1) == (False,())
