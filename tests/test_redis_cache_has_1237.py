from unittest.mock import Mock
from pyweb.services import RedisCache

def test_redis_has_checks_prefixed_key():
    cache=RedisCache.__new__(RedisCache)
    cache.client=Mock()
    cache.prefix="tenant:"
    cache.client.exists.return_value=1
    assert cache.has("null")
    cache.client.exists.assert_called_once_with("tenant:null")
    cache.client.exists.return_value=0
    assert not cache.has("missing")
