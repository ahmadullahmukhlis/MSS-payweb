import pytest
from pyweb.services import Cache


def test_compare_swap_lifetimes(monkeypatch):
    monkeypatch.setattr("pyweb.services.time.monotonic", lambda: 100.0)
    cache = Cache()
    cache.put("a", 1, ttl=10)
    cache.put("b", 2, ttl=20)
    assert cache.compare_and_swap_many_for({"a": (1, 3, None), "b": (2, 4, 60)})
    assert cache.get_many(["a", "b"]) == {"a": 3, "b": 4}
    assert cache.ttl_many(["a", "b"]) == {"a": 10, "b": 60}
    assert cache.compare_and_swap_many_for({})


@pytest.mark.parametrize("expected", [9, True])
def test_compare_swap_failure_is_atomic(expected):
    cache = Cache()
    cache.put("a", 1)
    cache.put("b", 1)
    assert not cache.compare_and_swap_many_for({"a": (1, 2, 30), "b": (expected, 2, 30)})
    assert cache.get_many(["a", "b"]) == {"a": 1, "b": 1}


@pytest.mark.parametrize("ttl", [0, True, float("nan"), -1])
def test_compare_swap_invalid_ttl(ttl):
    cache = Cache()
    cache.put("a", 1)
    with pytest.raises(ValueError):
        cache.compare_and_swap_many_for({"a": (1, 2, ttl)})
    assert cache.get("a") == 1


def test_compare_swap_missing_key():
    cache = Cache()
    cache.put("a", 1)
    assert not cache.compare_and_swap_many_for({"a": (1, 2, None), "missing": (None, 2, 30)})
    assert cache.get("a") == 1
    assert not cache.has("missing")
