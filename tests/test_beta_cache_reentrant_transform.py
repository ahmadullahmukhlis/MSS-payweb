import pytest
from pyweb.services import Cache


def test_transform_preserves_reentrant_replacement():
    cache = Cache()
    cache.put("key", 1)

    def transform(value):
        cache.put("key", 2)
        return value + 10

    with pytest.raises(RuntimeError, match="Cache entry changed"):
        cache.transform_existing("key", transform)
    assert cache.get("key") == 2


def test_forget_if_preserves_reentrant_replacement():
    cache = Cache()
    cache.put("key", 1)

    def predicate(value):
        cache.put("key", 2)
        return True

    assert cache.forget_if("key", predicate) is False
    assert cache.get("key") == 2


def test_normal_transform_and_forget():
    cache = Cache()
    cache.put("key", 1)
    assert cache.transform_existing("key", lambda value: value + 1) == 2
    assert cache.forget_if("key", lambda value: value == 2) is True
    assert not cache.has("key")
