import pytest
from pyweb.services import Cache


def test_cache_loader_rejects_huge_ttl_without_calling_loader():
    cache = Cache()
    def loader(key):
        raise AssertionError("loader must not run")
    with pytest.raises(ValueError):
        cache.remember_many(["key"], loader, ttl=10**500)
    assert not cache.has("key")
