from unittest.mock import Mock
import pytest
from pyweb.services import RedisCache

def test_redis_batch_reads_preserve_null_and_prefix():
    cache=object.__new__(RedisCache)
    cache.client=Mock()
    cache.prefix="app:"
    cache.client.mget.return_value=["null",None,"42"]
    assert cache.get_many(["a","b","c"],"missing")=={"a":None,"b":"missing","c":42}
    cache.client.mget.assert_called_once_with(["app:a","app:b","app:c"])
    assert cache.get_many([])=={}
    with pytest.raises(ValueError):cache.get_many(["a","a"])
    assert cache.client.mget.call_count==1
