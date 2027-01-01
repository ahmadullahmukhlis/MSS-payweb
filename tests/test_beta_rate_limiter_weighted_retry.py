from types import SimpleNamespace
from pyweb.services import RateLimiter
import pyweb.services as services


def test_weighted_retry_considers_capacity_and_history(monkeypatch):
    clock = SimpleNamespace(monotonic=lambda: 100.0)
    monkeypatch.setattr(services, "time", clock)
    limiter = RateLimiter(2, 60, max_keys=2)
    assert limiter.allow("a")
    clock.monotonic = lambda: 110.0
    assert limiter.allow("b")
    clock.monotonic = lambda: 120.0
    assert limiter.retry_after_many_keys({"a": 2, "c": 1}) == 50
    assert limiter.retry_after_many_keys({"a": 3}) is None
    assert limiter.retry_after_many_keys({"a": 1, "b": 1}) == 0
    assert limiter.remaining("a") == 1
    assert limiter.remaining("b") == 1
