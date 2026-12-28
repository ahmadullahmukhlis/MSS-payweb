import pytest
from pyweb import cache_explicit_negative_lookup as m
class Backend:
    def __init__(self):self.rows={}
    def get(self,k):return self.rows.get(k)
    def put(self,k,v,t):self.rows[k]=v
    def forget(self,k):return self.rows.pop(k,None)
def lookup():return m.NegativeLookup(Backend())

def test_backend_contract_and_key_validation():
    with pytest.raises(TypeError):m.NegativeLookup(object())
    n=lookup()
    for k in ("",1,"x\n","x"*513):
        with pytest.raises(ValueError):n.lookup(k,lambda:pytest.fail("loader"))
        with pytest.raises(ValueError):n.remember(k,1)

def test_inventory_preflight():
    n=lookup()
    for keys in ({"a":1},None,["a","b\n"]):
        with pytest.raises(ValueError):n.lookup_many(keys,lambda _:pytest.fail("loader"))
    with pytest.raises(ValueError):m.negative_batch_load(n,[],None)

def test_invalid_cached_entries_reloaded_and_budgeted():
    n=lookup();n.remember("a","bad")
    valid=lambda k,v:type(v) is int
    with pytest.raises(ValueError):m.negative_validated_batch(n,["a"],lambda _:pytest.fail("loader"),validate=valid,max_load=0)
    assert m.negative_validated_batch(n,["a","b"],lambda keys:dict.fromkeys(keys,1),validate=valid)=={"a":1,"b":1}

def test_validation_before_publish():
    n=lookup()
    with pytest.raises(ValueError):m.negative_validated_batch(n,["a","b"],lambda _:{"a":1,"b":"bad"},validate=lambda k,v:type(v) is int)
    assert not n.cache.rows

def test_negative_bypass_and_authorization():
    n=lookup();n.remember("a",None)
    with pytest.raises(PermissionError):m.negative_authorized_batch(n,["a"],lambda _:pytest.fail("loader"),actor=1,authorize=lambda *_:False,validate=lambda *_:True)
    assert m.negative_validated_batch(n,["a"],lambda _:{"a":None},validate=lambda *_:True,cache_misses=False)=={"a":None}
    assert n.cached_state("a")=={"state":"absent"}
