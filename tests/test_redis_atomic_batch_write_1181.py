from unittest.mock import MagicMock
import pytest
from pyweb.services import RedisCache

def test_redis_batch_write():
    cache=RedisCache.__new__(RedisCache)
    cache.client=MagicMock()
    cache.prefix="app:"
    with pytest.raises(ValueError):cache.put_many({"a":1,"b":float("nan")})
    cache.client.pipeline.assert_not_called()
    assert cache.put_many({"a":1,"b":2},ttl=30)==2
    cache.client.pipeline.assert_called_once_with(transaction=True)
    pipe=cache.client.pipeline.return_value.__enter__.return_value
    assert [c.args for c in pipe.set.call_args_list]==[("app:a","1"),("app:b","2")]
    assert all(c.kwargs=={"ex":30} for c in pipe.set.call_args_list)
    pipe.execute.assert_called_once()
