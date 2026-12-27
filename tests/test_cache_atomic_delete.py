import pytest
from pyweb.services import Cache

def test_atomic_delete():
    cache = Cache()
    cache.put_many({"a": 1, "b": None})
    assert not cache.compare_and_delete_many({"a": True, "b": None})
    assert cache.has("a") and cache.has("b")
    assert not cache.compare_and_delete_many({"a": 1, "missing": 2})
    assert cache.compare_and_delete_many({"a": 1, "b": None})
    assert not cache.has("a") and not cache.has("b")

def test_expired_entry(monkeypatch):
    monkeypatch.setattr("pyweb.services.time.monotonic", lambda: 10)
    cache = Cache()
    cache.put("a", 1, ttl=1)
    cache.put_forever("b", 2)
    monkeypatch.setattr("pyweb.services.time.monotonic", lambda: 11)
    assert not cache.compare_and_delete_many({"a": 1, "b": 2})
    assert cache.has("b")

@pytest.mark.parametrize("value", [{}, [], {"": 1}, {1: 2}])
def test_invalid_selection(value):
    with pytest.raises(ValueError):
        Cache().compare_and_delete_many(value)
