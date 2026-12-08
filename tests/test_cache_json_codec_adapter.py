import pytest
from pyweb.services import Cache
from pyweb.cache_json_codec_adapter import JsonCache
def test_codec():
    cache=JsonCache(Cache(),max_bytes=20)
    original={"id":1}
    cache.put("item",original)
    original["id"]=2
    assert cache.get("item")=={"id":1}
    with pytest.raises(ValueError):cache.put("large","x"*30)
    assert cache.get("missing",3)==3
