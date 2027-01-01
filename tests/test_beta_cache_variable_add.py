import pytest
from pyweb.services import Cache


def test_add_many_for(monkeypatch):
    clock = [100.0]
    monkeypatch.setattr("pyweb.services.time.monotonic", lambda: clock[0])
    cache = Cache()
    cache.put("live", None, ttl=10)
    cache.put("expired", 1, ttl=2)
    clock[0] = 102.0
    assert cache.add_many_for({"live": (3, 60), "expired": (4, 30),
                               "new": (5, 40)}) == {
        "live": False, "expired": True, "new": True}
    assert cache.has("live") and cache.get("live") is None
    assert cache.get_many(["expired", "new"]) == {"expired": 4, "new": 5}
    assert cache.ttl_many(["live", "expired", "new"]) == {
        "live": 8, "expired": 30, "new": 40}
    assert cache.add_many_for({}) == {}


@pytest.mark.parametrize("bad", [0, True, -1, float("nan"), float("inf"), 31536001])
def test_add_many_for_preflight(bad):
    cache = Cache()
    with pytest.raises(ValueError):
        cache.add_many_for({"a": (1, 30), "b": (2, bad)})
    assert not cache.has("a")
    assert not cache.has("b")


def test_add_many_for_invalid_key_and_batch():
    cache = Cache()
    with pytest.raises(ValueError):
        cache.add_many_for({"": (1, 30)})
    with pytest.raises(ValueError):
        cache.add_many_for({str(i): (i, 30) for i in range(501)})
    assert cache.active_count() == 0
