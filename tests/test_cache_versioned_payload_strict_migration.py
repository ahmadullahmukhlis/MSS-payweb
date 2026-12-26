import pytest
from pyweb.cache_versioned_payload_adapter import VersionedPayloadCache

class Cache:
    def __init__(self):self.rows={}
    def get(self,key):return self.rows.get(key)
    def put(self,key,value,ttl):self.rows[key]=value

def test_strict_inventory_and_failed_migration():
    backend=Cache()
    cache=VersionedPayloadCache(backend,2)
    backend.rows["bad"]={"schema":2,"data":1,"extra":True}
    assert not cache.contains("bad")
    assert cache.get("bad") is None
    backend.rows["old"]={"schema":1,"data":{"n":1}}
    def fail(version,data):
        data["n"]=9
        raise ValueError("failed")
    with pytest.raises(ValueError):cache.get("old",migrate=fail)
    assert backend.rows["old"]["data"]=={"n":1}
    async def migrate(version,data):return data
    with pytest.raises(TypeError):cache.get("old",migrate=migrate)
    assert cache.payload_version("old")==1
