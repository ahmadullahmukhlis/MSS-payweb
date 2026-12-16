from unittest.mock import Mock
import pytest
from pyweb.services import RedisCache

def test_invalid_redis_writes_do_not_reach_server():
    cache=RedisCache.__new__(RedisCache)
    cache.client=Mock()
    cache.prefix="app:"
    for key,value,ttl in [("x",1,True),("",1,60),("x",float("nan"),60)]:
        with pytest.raises(ValueError):cache.put(key,value,ttl)
    cache.client.set.assert_not_called()
    cache.put("x",None,60)
    cache.client.set.assert_called_once_with("app:x","null",ex=60)
