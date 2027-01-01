import pytest
from pyweb.services import Cache


def test_variable_lifetimes_validate_before_publication():
    cache = Cache()
    cache.put("a", "old")
    with pytest.raises(ValueError, match="Invalid TTL"):
        cache.put_many_for({"a": ("new", 60), "b": (2, 0)})
    assert cache.get("a") == "old"
    assert not cache.has("b")
    assert cache.put_many_for({"a": ("new", 60), "b": (2, 120)}) == 2
    assert cache.get_many(["a", "b"]) == {"a": "new", "b": 2}
    assert 0 < cache.ttl("a") <= 60
    assert 60 < cache.ttl("b") <= 120
    assert cache.put_many_for({}) == 0
