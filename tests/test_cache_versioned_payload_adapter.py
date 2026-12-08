from pyweb.services import Cache
from pyweb.cache_versioned_payload_adapter import VersionedPayloadCache
def test_version():
    backend=Cache()
    old=VersionedPayloadCache(backend,1)
    new=VersionedPayloadCache(backend,2)
    old.put("item",{"id":1})
    assert new.get("item") is None
    assert old.get("item")=={"id":1}
    new.put("item",None)
    assert new.get("item","missing") is None
