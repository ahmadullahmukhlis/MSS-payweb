from pyweb.services import Cache
import pytest
def test_batch_invalidation():
    cache=Cache()
    cache.put_many({"a":1,"b":2,"c":3})
    with pytest.raises(ValueError):cache.forget_many(["a","a"])
    assert cache.get("a")==1
    assert cache.forget_many(["a","b","missing"])==2
    assert cache.get("a") is None and cache.get("c")==3
