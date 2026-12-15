from unittest.mock import Mock
import pytest
from pyweb.services import RedisCache

def test_redis_batch_invalidation():
    cache=RedisCache.__new__(RedisCache)
    cache.client=Mock()
    cache.prefix="app:"
    cache.client.delete.return_value=2
    assert cache.forget_many([])==0
    with pytest.raises(ValueError):cache.forget_many(["a","a"])
    cache.client.delete.assert_not_called()
    assert cache.forget_many(["a","b"])==2
    cache.client.delete.assert_called_once_with("app:a","app:b")
