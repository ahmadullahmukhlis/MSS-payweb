import pytest
from pyweb.services import Cache

def test_expiry_snapshot(monkeypatch):
    monkeypatch.setattr("pyweb.services.time.monotonic", lambda: 10)
    cache = Cache()
    cache.put("expired", None, ttl=1)
    cache.put("active", False, ttl=5)
    cache.put_forever("forever", None)
    monkeypatch.setattr("pyweb.services.time.monotonic", lambda: 12)
    assert cache.expiry_snapshot(["expired", "active", "forever", "missing"]) == {
        "expired": {"state": "expired", "ttl": 0},
        "active": {"state": "active", "ttl": 3},
        "forever": {"state": "persistent", "ttl": None},
        "missing": {"state": "missing", "ttl": None}}
    assert cache.expired_count() == 1

@pytest.mark.parametrize("keys", ["a", ["a","a"], [""], [1]])
def test_invalid_keys(keys):
    with pytest.raises(ValueError):
        Cache().expiry_snapshot(keys)
