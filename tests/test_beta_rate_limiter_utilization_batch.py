import pytest
from pyweb.services import RateLimiter


def test_utilization_many(monkeypatch):
    clock = [100.0]
    monkeypatch.setattr("pyweb.services.time.monotonic", lambda: clock[0])
    limiter = RateLimiter(2, 10)
    assert limiter.allow("a")
    assert limiter.utilization_many(["a", "b"]) == {"a": 0.5, "b": 0.0}
    clock[0] = 110.0
    assert limiter.utilization_many(["a"]) == {"a": 0.0}
    assert len(limiter.hits["a"]) == 1
    with pytest.raises(ValueError):
        limiter.utilization_many(["a", "a"])
