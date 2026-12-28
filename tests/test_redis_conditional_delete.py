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


def test_redis_replace_many_ttl():
    from pyweb.cache_bulk_read_through import BulkCache
    fakeredis=pytest.importorskip("fakeredis")
    cache=RedisCache.__new__(RedisCache)
    cache.client=fakeredis.FakeRedis(decode_responses=True)
    cache.prefix="replace-test:"
    cache.put("a",None,ttl=10)
    assert cache.replace("a",1)
    assert 0<cache.ttl("a")<=10
    assert BulkCache(cache).replace_many({"a":2,"b":3},ttl=120)=={"a":True,"b":False}
    assert 110<cache.ttl("a")<=120
    assert cache.get("a")==2 and not cache.has("b")
    with pytest.raises(ValueError):cache.replace("a",3,ttl=True)
    assert cache.get("a")==2
