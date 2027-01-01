import pytest
from pyweb.services import Cache


def test_touch_many_for(monkeypatch):
    clock = [100.0]
    monkeypatch.setattr("pyweb.services.time.monotonic", lambda: clock[0])
    cache = Cache()
    cache.put("a", None, ttl=10)
    cache.put("b", 2, ttl=20)
    cache.put("expired", 3, ttl=1)
    clock[0] = 102.0
    assert cache.touch_many_for({"a": 30, "b": 60, "expired": 50, "missing": 20}) == {
        "a": True, "b": True, "expired": False, "missing": False}
    assert cache.ttl_many(["a", "b", "expired", "missing"]) == {
        "a": 30, "b": 60, "expired": None, "missing": None}
    assert cache.has("a") and cache.get("a") is None
    assert cache.get("b") == 2
    assert cache.touch_many_for({}) == {}


@pytest.mark.parametrize("bad", [0, -1, True, float("nan"), float("inf"), 31536001])
def test_touch_many_for_preflight(bad, monkeypatch):
    monkeypatch.setattr("pyweb.services.time.monotonic", lambda: 100.0)
    cache = Cache()
    cache.put("a", 1, ttl=10)
    with pytest.raises(ValueError):
        cache.touch_many_for({"a": 60, "b": bad})
    assert cache.ttl("a") == 10
