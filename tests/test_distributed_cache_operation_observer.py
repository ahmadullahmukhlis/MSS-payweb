from pyweb.services import Cache
from pyweb.distributed_cache_operation_observer import ObservedCache
def test_observer():
    records=[]
    cache=ObservedCache(Cache(),records.append,clock=lambda:0)
    cache.put("private-key","private-value")
    assert cache.get("private-key")=="private-value"
    cache.forget("private-key")
    assert [r["operation"] for r in records]==["put","get","forget"]
    assert all(r["status"]=="completed" for r in records)
