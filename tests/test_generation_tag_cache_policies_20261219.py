import pytest
from pyweb import cache_tag_generation as m
class Cache:
    def __init__(self):self.data={}
    def get(self,k,default=None):return self.data.get(k,default)
    def put(self,k,v,ttl):self.data[k]=v
def tagged():return m.TaggedCache(Cache())

def test_validate_tag():
    with pytest.raises(ValueError):m.validate_tag("")

def test_normalize_tags():
    assert m.normalize_tags(["b","a","a"])==("a","b")

def test_validate_entry_ttl():
    with pytest.raises(ValueError):m.validate_entry_ttl(tagged(),True)

def test_put_checked():
    assert m.put_checked(tagged(),["a"],"key",None) is None

def test_get_checked():
    t=tagged();m.put_checked(t,["a"],"k",2);assert m.get_checked(t,["a"],"k")==2

def test_lookup_many():
    assert m.lookup_many(tagged(),["a"],["missing"])=={}

def test_invalidate_many():
    assert m.invalidate_many(tagged(),["b","a"])==("a","b")

def test_invalidate_authorized():
    with pytest.raises(PermissionError):m.invalidate_authorized(tagged(),["a"],actor=1,authorize=lambda *a:False)

def test_tagged_scope():
    assert m.tagged_scope(tagged(),"other").namespace=="other"

def test_tag_report():
    assert m.tag_report(tagged(),["a"],["k"])["misses"]==1
