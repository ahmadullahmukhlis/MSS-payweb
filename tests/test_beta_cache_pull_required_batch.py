import pytest
from pyweb.services import Cache


def test_pull_many_or_fail():
    cache = Cache()
    cache.put("a", None)
    cache.put("b", 2)
    with pytest.raises(KeyError):
        cache.pull_many_or_fail(["a", "missing"])
    assert cache.has("a")
    assert cache.pull_many_or_fail(["b", "a"]) == {"b": 2, "a": None}
    assert not cache.has("a") and not cache.has("b")
    with pytest.raises(ValueError):
        cache.pull_many_or_fail(["a", "a"])
