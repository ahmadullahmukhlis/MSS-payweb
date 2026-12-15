from unittest.mock import Mock
from pyweb.services import RedisCache

def test_redis_ttl():
    cache=RedisCache.__new__(RedisCache)
    cache.prefix="app:"
    cache.client=Mock()
    cache.client.pttl.side_effect=[2500,-2,-1,0]
    assert cache.ttl("key")==2.5
    assert cache.ttl("key") is None
    assert cache.ttl("key")==float("inf")
    assert cache.ttl("key")==0
    cache.client.pttl.assert_called_with("app:key")
