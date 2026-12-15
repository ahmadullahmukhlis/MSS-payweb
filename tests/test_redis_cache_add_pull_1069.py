from unittest.mock import Mock
import pytest
from pyweb.services import RedisCache

def test_redis_atomic_add_and_pull():
    c=object.__new__(RedisCache);c.client=Mock();c.prefix="test:"
    c.client.set.return_value=True
    assert c.add("key",None,ttl=30)
    c.client.set.assert_called_once_with("test:key","null",ex=30,nx=True)
    c.client.set.return_value=None
    assert not c.add("key",1)
    c.client.getdel.side_effect=["null",None]
    assert c.pull("key","missing") is None
    assert c.pull("key","missing")=="missing"
    with pytest.raises(ValueError):c.add("key",1,ttl=True)
