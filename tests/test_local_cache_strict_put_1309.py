import pytest
from pyweb.services import Cache

def test_invalid_local_cache_write_preserves_value():
    cache=Cache()
    cache.put("key","old",60)
    for ttl in (True,0,-1,float("nan"),float("inf"),31536001):
        with pytest.raises(ValueError):cache.put("key","new",ttl)
        assert cache.get("key")=="old"
