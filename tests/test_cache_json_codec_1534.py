import pytest
from pyweb.cache_json_codec import JsonCacheCodec
def test_codec():
    c=JsonCacheCodec()
    assert c.decode(c.encode({"a":[1]}))=={"a":[1]}
    assert c.encode(None)==b"null"
    assert c.decode(c.encode("é"))=="é"
    with pytest.raises(ValueError): JsonCacheCodec(1).encode("abc")
    with pytest.raises(ValueError): c.decode(b"NaN")
