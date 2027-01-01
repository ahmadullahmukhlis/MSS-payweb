import pytest
from pyweb.services import Cache


def test_replace_many_for(monkeypatch):
    clock = [100.0]
    monkeypatch.setattr("pyweb.services.time.monotonic", lambda: clock[0])
    cache = Cache()
    cache.put("a", 1, ttl=10)
    cache.put("b", 2, ttl=20)
    cache.put("expired", 3, ttl=1)
    clock[0] = 102.0
    assert cache.replace_many_for({"a": (None, None), "b": (4, 60),
                                   "expired": (5, 10), "missing": (6, 10)}) == {
        "a": True, "b": True, "expired": False, "missing": False}
    assert cache.ttl_many(["a", "b", "expired", "missing"]) == {
        "a": 8, "b": 60, "expired": None, "missing": None}
    assert cache.has("a") and cache.get("a") is None
    assert cache.get("b") == 4
    assert cache.replace_many_for({}) == {}


@pytest.mark.parametrize("bad", [0, True, float("nan"), float("inf"), -1])
def test_replace_many_for_preflight(monkeypatch, bad):
    monkeypatch.setattr("pyweb.services.time.monotonic", lambda: 100.0)
    cache = Cache()
    cache.put("a", 1, ttl=10)
    with pytest.raises(ValueError):
        cache.replace_many_for({"a": (2, 60), "b": (3, bad)})
    assert cache.get("a") == 1
    assert cache.ttl("a") == 10
