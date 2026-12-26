import pytest
from pyweb.cache_versioned_keys import VersionedCache,version_transform_promote

class Backend:
    def __init__(self):self.data={}
    def get(self,key,default=None):return self.data.get(key,default)
    def put(self,key,value,ttl):self.data[key]=value

def test_transformed_promotion():
    cache=VersionedCache(Backend(),"items","v2")
    old=cache.with_version("v1")
    old.put("a",{"count":1})
    def transform(value):
        value["count"]+=1
        return value
    with pytest.raises(ValueError):version_transform_promote(cache,"a","v1",transform,validate=lambda v:False)
    assert cache.get("a") is None
    assert version_transform_promote(cache,"a","v1",transform,validate=lambda v:v["count"]==2)
    assert cache.get("a")=={"count":2} and old.get("a")=={"count":1}
    assert not version_transform_promote(cache,"a","v1",transform,validate=lambda v:True)
