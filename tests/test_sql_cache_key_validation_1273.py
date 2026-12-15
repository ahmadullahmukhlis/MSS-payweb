import pytest
from unittest.mock import Mock
from pyweb.distributed import DatabaseCache

def test_invalid_cache_keys():
    cache=DatabaseCache(Mock(),"tenant")
    for key in ("",None,True,"a\x00","a\n"):
        with pytest.raises(ValueError):cache._key(key)
    assert cache._key("nested:key")=="tenant:nested:key"
