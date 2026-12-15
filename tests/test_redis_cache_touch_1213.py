from unittest.mock import Mock
import pytest
from pyweb.services import RedisCache

def test_redis_touch():
    cache=RedisCache.__new__(RedisCache)
    cache.client=Mock()
    cache.prefix="app:"
    with pytest.raises(ValueError):cache.touch("x",ttl=True)
    cache.client.expire.assert_not_called()
    cache.client.expire.return_value=True
    assert cache.touch("x",ttl=60)
    cache.client.expire.assert_called_once_with("app:x",60)
    cache.client.expire.return_value=False
    assert not cache.touch("missing")
