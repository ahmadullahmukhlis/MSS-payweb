import pytest
from pyweb.services import RedisCache

def test_conditional_delete_many():
    fakeredis = pytest.importorskip("fakeredis")
    cache = RedisCache.__new__(RedisCache)
    cache.client = fakeredis.FakeRedis(decode_responses=True)
    cache.prefix = "test:"
    cache.put_many_forever({"a":1, "b":None})
    assert not cache.compare_and_delete_many({"a":True, "b":None})
    assert cache.has("a") and cache.has("b")
    assert not cache.compare_and_delete_many({"a":1, "missing":2})
    assert cache.compare_and_delete_many({"a":1, "b":None})
    assert not cache.has("a") and not cache.has("b")
