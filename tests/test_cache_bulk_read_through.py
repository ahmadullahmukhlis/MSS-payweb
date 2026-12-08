import pytest
from pyweb.services import Cache
from pyweb.cache_bulk_read_through import BulkCache

def test_bulk():
    cache=Cache()
    cache.put("a",None)
    bulk=BulkCache(cache)
    calls=[]
    def load(keys):
        calls.append(keys)
        return {"b":2}
    assert bulk.get_many(["a","b","b"],load)=={"a":None,"b":2}
    assert calls==[("b",)]
    assert bulk.get_many(["b"],lambda _:pytest.fail("miss"))=={"b":2}
    with pytest.raises(ValueError):bulk.get_many(["c"],lambda _: {})
