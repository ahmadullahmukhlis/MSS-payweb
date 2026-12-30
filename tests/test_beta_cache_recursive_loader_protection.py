import pytest
from pyweb.services import Cache


def test_recursive_cache_loader_fails_without_poisoning_cache():
    cache=Cache()
    with pytest.raises(RuntimeError,match="Recursive cache loader"):
        cache.remember("key",lambda:cache.remember("key",lambda:1))
    assert not cache.has("key")
    assert cache.remember("key",lambda:7)==7
    assert cache.remember("another",lambda:cache.remember("nested",lambda:9))==9


def test_loader_failure_releases_recursion_marker():
    cache=Cache()
    def fail():
        raise ValueError("failed")
    with pytest.raises(ValueError,match="failed"):
        cache.remember("key",fail)
    assert cache.remember("key",lambda:1)==1
