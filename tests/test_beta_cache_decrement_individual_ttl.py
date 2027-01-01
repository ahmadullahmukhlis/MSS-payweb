import pytest
from pyweb.services import Cache


def test_decrement_many_for(monkeypatch):
    clock = [100.0]
    monkeypatch.setattr("pyweb.services.time.monotonic", lambda: clock[0])
    cache = Cache()
    cache.put("live", 5, ttl=10)
    cache.put("expired", 9, ttl=1)
    clock[0] = 102.0
    assert cache.decrement_many_for({"live": (2, 60), "expired": (3, 20),
                                     "new": (0, 30)}) == {
        "live": 3, "expired": -3, "new": 0}
    assert cache.ttl_many(["live", "expired", "new"]) == {
        "live": 8, "expired": 20, "new": 30}
    assert cache.decrement_many_for({}) == {}


@pytest.mark.parametrize("pair", [(-1, 30), (True, 30), (1, 0), (1,), (1, float("nan"))])
def test_invalid_decrement_preflight(pair):
    cache = Cache()
    cache.put("a", 5)
    with pytest.raises(ValueError):
        cache.decrement_many_for({"a": (1, 30), "b": pair})
    assert cache.get("a") == 5
    assert not cache.has("b")


def test_decrement_type_failure_is_atomic():
    cache = Cache()
    cache.put("a", 5)
    cache.put("b", "invalid")
    with pytest.raises(TypeError):
        cache.decrement_many_for({"a": (1, 30), "new": (2, 30), "b": (1, 30)})
    assert cache.get("a") == 5
    assert not cache.has("new")
