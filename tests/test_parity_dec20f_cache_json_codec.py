import pytest
from pyweb.cache_json_codec import JsonCacheCodec

def test_strict_cache_json():
    codec=JsonCacheCodec()
    assert codec.decode(codec.encode({"name":"سلام"}))=={"name":"سلام"}
    for value in (b'{"a":1,"a":2}',b'1e999',b'"\\ud800"'):
        with pytest.raises(ValueError):codec.decode(value)
