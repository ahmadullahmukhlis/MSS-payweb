from types import SimpleNamespace
import pytest
from pyweb.services import RedisCache


def test_redis_single_key_operations_validate_before_network_access():
    cache=object.__new__(RedisCache)
    cache.prefix="test:"
    cache.client=object()
    for key in ("",None,[],1):
        for invoke in (
            lambda:cache.get(key),
            lambda:cache.add(key,1),
            lambda:cache.pull(key),
            lambda:cache.has(key),
            lambda:cache.ttl(key),
            lambda:cache.touch(key),
            lambda:cache.forget(key),
        ):
            with pytest.raises(ValueError,match="Invalid cache selection"):
                invoke()
    cache.client=SimpleNamespace(get=lambda key:"1",exists=lambda key:1)
    assert cache.get("key")==1
    assert cache.has("key")
