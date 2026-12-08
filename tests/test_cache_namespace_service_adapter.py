from pyweb.services import Cache
from pyweb.cache_namespace_service_adapter import NamespacedCache
def test_isolation():
    cache=Cache()
    a,b=NamespacedCache(cache,"a"),NamespacedCache(cache,"b")
    a.put("key",1)
    b.put("key",2)
    a.forget("key")
    assert a.get("key") is None and b.get("key")==2
