import pytest
from pyweb.cache_bounded_lru import ExpiringLRU

def test_touch_preserves_value_at_expiry_boundary():
    now=[0]
    cache=ExpiringLRU(2,clock=lambda:now[0])
    cache.put("a","original",5)
    stamps=iter([4,6])
    cache._clock=lambda:next(stamps)
    assert cache.touch("a",10)
    assert cache.get("a")=="original"

def test_touch_expired_and_invalid():
    now=[0]
    cache=ExpiringLRU(1,clock=lambda:now[0])
    cache.put("a",1,1)
    now[0]=1
    assert not cache.touch("a",5)
    with pytest.raises(ValueError):cache.touch("missing",0)
