import pytest
from pyweb.cache_transactional_invalidation_plan import invalidation_retry_authorized,invalidation_validate_report

def test_retry_preflight():
    class Cache:
        def __init__(self):self.calls=[]
        def forget(self,key):self.calls.append(key)
    cache=Cache()
    report={"committed":True,"completed":("a",),"failed":("b","c")}
    with pytest.raises(ValueError):invalidation_retry_authorized(cache,report,["a","b"],actor="owner",authorize=lambda *args:True)
    with pytest.raises(PermissionError):invalidation_retry_authorized(cache,report,["a","b","c"],actor="owner",authorize=lambda a,k:k=="b")
    assert cache.calls==[]
    assert invalidation_retry_authorized(cache,report,["a","b","c"],actor="owner",authorize=lambda *args:True)=={"committed":True,"completed":("a","b","c"),"failed":()}
    assert cache.calls==["b","c"]

def test_combined_budget():
    with pytest.raises(ValueError):invalidation_validate_report({"committed":True,"completed":tuple(str(i) for i in range(500)),"failed":("extra",)})
