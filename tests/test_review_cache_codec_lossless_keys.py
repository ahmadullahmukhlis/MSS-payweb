import pytest
from pyweb.cache_json_codec import JsonCacheCodec

def test_nonstring_nested_keys():
    with pytest.raises(ValueError):JsonCacheCodec().encode({"nested":{1:"a"}})

def test_valid_document():
    codec=JsonCacheCodec()
    value={"nested":[1,True,None]}
    assert codec.decode(codec.encode(value))==value
