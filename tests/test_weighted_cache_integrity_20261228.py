import pytest
from pyweb.cache_weighted_lru import WeightedLRU

def cache(weigh=lambda k,v:len(v)):
    return WeightedLRU(max_weight=6,max_items=3,weigh=weigh)

def test_batch_keys_preflight_before_callbacks():
    calls=[]
    c=cache(lambda k,v:calls.append(k) or 1)
    for entries in ([("a",1),("a",2)],[("a",1),("b",)],[("a",1),([],2)],{"a":1}):
        with pytest.raises(ValueError):c.put_many(entries)
        with pytest.raises(ValueError):c.put_without_eviction(entries)
    assert not calls and not c.snapshot()

def test_selection_rejects_scalar_and_mapping():
    c=cache()
    for keys in ("ab",{"a":1},[[]]):
        with pytest.raises(ValueError):c.get_many(keys)

def test_identity_removal_and_accounting():
    c=cache()
    value=[1,2]
    c.put("a",value)
    assert not c.compare_and_remove("a",[1,2])
    assert c.compare_and_remove("a",value)
    assert c.remaining_capacity()=={"items":3,"weight":6}

def test_weighted_snapshot_and_capacity():
    c=cache();c.put_many([("a","12"),("b","3")])
    assert c.weighted_snapshot()==(("a","12",2),("b","3",1))
    assert c.remaining_capacity()=={"items":1,"weight":3}

def test_reweigh_preserves_recency_and_budget():
    c=cache();value=[1];c.put("a",value);c.put("b",[1,2,3])
    value.extend([2,3])
    assert c.reweigh("a")== (True,())
    assert c.statistics()["weight"]==6
    assert c.weighted_snapshot()[0][0]=="a"
    value.append(4)
    assert c.reweigh("a")== (False,())
    assert c.statistics()["weight"]==6

def test_reweigh_does_not_overwrite_reentrant_update():
    c=None
    def weigh(k,v):
        if v==[1,2]:c.put(k,[9])
        return len(v)
    c=cache(weigh)
    value=[1];c.put("a",value);value.append(2)
    assert c.reweigh("a")== (False,())
    assert c.snapshot()==(("a",[9]),)
