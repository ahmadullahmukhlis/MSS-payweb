import pytest
from pyweb.services import Cache


@pytest.mark.parametrize("ttl",[10**1000,-10**1000,True,0,float("inf"),float("nan")])
def test_invalid_replacement_ttl_preserves_original_value(ttl):
    cache=Cache()
    cache.put("key","original")
    with pytest.raises(ValueError,match="Invalid TTL"):
        cache.replace("key","replacement",ttl=ttl)
    assert cache.get("key")=="original"


def test_valid_replacement_preserves_existing_expiry():
    cache=Cache()
    cache.put("key",1,ttl=60)
    expiry=cache._data["key"][1]
    assert cache.replace("key",2)
    assert cache.get("key")==2
    assert cache._data["key"][1]==expiry
