import pytest
from pyweb.services import Cache


def test_increment_many_for_preserves_live_expiry(monkeypatch):
    clock = [100.0]
    monkeypatch.setattr("pyweb.services.time.monotonic", lambda: clock[0])
    cache = Cache()
    cache.put("live", 5, ttl=10)
    cache.put("expired", 8, ttl=1)
    clock[0] = 102.0
    assert cache.increment_many_for({"live": (2, 60), "expired": (3, 20),
                                    "new": (-1, 30)}) == {
        "live": 7, "expired": 3, "new": -1}
    assert cache.ttl_many(["live", "expired", "new"]) == {
        "live": 8, "expired": 20, "new": 30}
    assert cache.increment_many_for({}) == {}


def test_increment_many_for_type_failure_is_atomic():
    cache = Cache()
    cache.put("a", 1)
    cache.put("b", "not an integer")
    with pytest.raises(TypeError):
        cache.increment_many_for({"a": (2, 30), "new": (1, 30), "b": (1, 30)})
    assert cache.get("a") == 1
    assert not cache.has("new")


@pytest.mark.parametrize("pair", [(True, 30), (1, 0), (1, float("nan")), (1, True), (1,)])
def test_increment_many_for_invalid_options(pair):
    cache = Cache()
    with pytest.raises(ValueError):
        cache.increment_many_for({"a": (1, 30), "b": pair})
    assert not cache.has("a")
