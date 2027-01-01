import pytest
from pyweb.services import Cache


def test_count_by_prefix(monkeypatch):
    clock = [100.0]
    monkeypatch.setattr("pyweb.services.time.monotonic", lambda: clock[0])
    cache = Cache()
    cache.put("p:a", 1, ttl=1)
    cache.put("p:b", 2, ttl=10)
    cache.put_forever("p:c", 3)
    cache.put("other", 4)
    clock[0] = 102.0
    assert cache.count_by_prefix("p:") == {"active": 2, "expired": 1, "persistent": 1}
    assert cache.count_by_prefix("none:") == {"active": 0, "expired": 0, "persistent": 0}
    with pytest.raises(ValueError):
        cache.count_by_prefix("")
