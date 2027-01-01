import pytest
from pyweb.services import Cache


def test_get_many_or_fail():
    cache = Cache()
    cache.put("a", None)
    cache.put("b", 2)
    assert list(cache.get_many_or_fail(["b", "a"])) == ["b", "a"]
    assert cache.get_many_or_fail(["a"]) == {"a": None}
    with pytest.raises(KeyError):
        cache.get_many_or_fail(["a", "missing"])
    with pytest.raises(ValueError):
        cache.get_many_or_fail(["a", "a"])
    assert cache.get_many_or_fail([]) == {}
