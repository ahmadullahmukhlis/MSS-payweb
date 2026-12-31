import pytest
from pyweb.services import Cache


@pytest.mark.parametrize("limit", [True, False, 0, -1, 501.5, "10"])
def test_invalid_prefix_eviction_limit_preserves_cache(limit):
    cache = Cache()
    cache.put("prefix:key", 1)
    with pytest.raises(ValueError):
        cache.forget_prefix("prefix:", limit=limit)
    assert cache.get("prefix:key") == 1


def test_valid_prefix_eviction_limit():
    cache = Cache()
    cache.put("prefix:a", 1)
    cache.put("prefix:b", 2)
    assert cache.forget_prefix("prefix:", limit=1) == 1
    assert cache.active_count() == 1
