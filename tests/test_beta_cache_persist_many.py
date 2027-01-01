import pytest
from pyweb.services import Cache


def test_persist_many(monkeypatch):
    clock = [100.0]
    monkeypatch.setattr("pyweb.services.time.monotonic", lambda: clock[0])
    cache = Cache()
    cache.put("live", None, ttl=10)
    cache.put("expired", 1, ttl=1)
    cache.put_forever("persistent", 2)
    clock[0] = 102.0
    assert cache.persist_many(["live", "expired", "missing", "persistent"]) == {
        "live": True, "expired": False, "missing": False, "persistent": True}
    clock[0] = 1000.0
    assert cache.has("live") and cache.get("live") is None
    assert cache.get("persistent") == 2
    assert cache.expiry_snapshot(["live", "expired"]) == {
        "live": {"state": "persistent", "ttl": None},
        "expired": {"state": "missing", "ttl": None}}
    assert cache.persist_many([]) == {}


@pytest.mark.parametrize("keys", [["a", "a"], ["a", ""], ["a", 1], "a", [str(i) for i in range(501)]])
def test_persist_many_invalid_selection(keys, monkeypatch):
    monkeypatch.setattr("pyweb.services.time.monotonic", lambda: 100.0)
    cache = Cache()
    cache.put("a", 1, ttl=10)
    with pytest.raises(ValueError):
        cache.persist_many(keys)
    assert cache.ttl("a") == 10
