import pytest
from pyweb import cache_tag_generation as m
class Backend:
    def __init__(self):self.rows={}
    def get(self,k,d=None):return self.rows.get(k,d)
    def put(self,k,v,t):self.rows[k]=v

def test_backend_and_inventory_validation():
    with pytest.raises(TypeError):m.TaggedCache(object())
    c=m.TaggedCache(Backend())
    for tags in (None,{"a":1}):
        with pytest.raises(ValueError):c.get(tags,"key")

def test_batch_snapshot_and_null_values():
    c=m.TaggedCache(Backend())
    assert c.put_many(["a"],{"x":1,"y":None})==2
    assert c.get_many(["a"],["x","y","z"])=={"x":1,"y":None}
    c.invalidate("a")
    assert c.get_many(["a"],["x","y"])=={}

def test_batch_preflight_before_cache_generation():
    backend=Backend();c=m.TaggedCache(backend)
    with pytest.raises(ValueError):c.put_many(["a"],{"x":1,"":2})
    assert not backend.rows

def test_remember_rejects_invalidated_load():
    c=m.TaggedCache(Backend())
    def load():
        c.invalidate("a")
        return "old"
    with pytest.raises(RuntimeError):c.remember(["a"],"x",load)
    assert c.get(["a"],"x") is None

def test_remember_preserves_null_hit():
    c=m.TaggedCache(Backend())
    assert c.remember(["a"],"x",lambda:None) is None
    assert c.remember(["a"],"x",lambda:pytest.fail("loader")) is None
