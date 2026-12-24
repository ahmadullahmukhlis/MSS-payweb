import pytest
from itertools import count
from concurrent.futures import ThreadPoolExecutor
from pyweb.cache_weighted_lru import WeightedLRU

def cache():
    return WeightedLRU(max_weight=5,max_items=3,weigh=lambda k,v:len(v) if v is not None else 1)

def test_batch_reads_recency_and_presence():
    c=cache()
    c.put_many([("a","12"),("b",None)])
    assert c.contains("b") and c.weight_of("b")==1
    assert c.weight_of("missing") is None
    assert c.peek_many(["b","missing","a"])=={"b":None,"a":"12"}
    assert c.snapshot()==(("a","12"),("b",None))
    assert c.get_many(["a","missing"])=={"a":"12"}
    assert c.snapshot()==(("b",None),("a","12"))
    assert c.statistics()["hits"]==c.statistics()["misses"]==1
    assert c.touch_many(["b","missing"])=={"b":True,"missing":False}
    assert c.snapshot()==(("a","12"),("b",None))
    with pytest.raises(ValueError):c.get_many(count())
    with pytest.raises(ValueError):c.pop_many(["a","a"])

def test_atomic_pop_requires_all():
    c=cache()
    c.put_many([("a","12"),("b",None)])
    assert c.pop_many(["a","missing"],require_all=True) is None
    assert c.contains("a")
    assert c.pop_many(["b","a"],require_all=True)=={"b":None,"a":"12"}
    assert c.statistics()["weight"]==0

def test_no_eviction_admission_accounts_for_replacements():
    c=cache()
    c.put_many([("a","1234"),("b","1")])
    assert c.put_without_eviction([("b","1234"),("a","1")])
    assert c.snapshot()==(("b","1234"),("a","1"))
    assert not c.put_without_eviction([("c","1")])
    assert c.snapshot()==(("b","1234"),("a","1"))
    assert c.statistics()["evictions"]==0

def test_concurrent_add_and_explicit_eviction():
    c=cache()
    with ThreadPoolExecutor(max_workers=4) as pool:
        result=list(pool.map(lambda n:c.put_if_absent("key",str(n)),range(4)))
    assert sum(v[0] for v in result)==1
    c.put("other","12")
    assert c.evict_to_weight(2)[0][0]=="key"
    before=c.reset_statistics()
    assert before["evictions"]==1
    assert c.statistics()["evictions"]==0
    assert c.statistics()["weight"]==2
