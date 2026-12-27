import pytest
from pyweb.services import RateLimiter

def test_preview_does_not_consume(monkeypatch):
    monkeypatch.setattr("pyweb.services.time.monotonic", lambda: 10)
    limiter = RateLimiter(3, 5, max_keys=2)
    assert limiter.allow_many("a", 2)
    assert limiter.preview_permits({"a": 2, "b": 1}) == {
        "allowed": False, "denied_keys": ("a",), "capacity_exceeded": False,
        "remaining": {"a": 1, "b": 3}}
    assert limiter.attempts("a") == 2
    assert limiter.attempts("b") == 0
    assert limiter.preview_permits({"a": 1, "b": 1})["allowed"]

def test_capacity_and_expiry(monkeypatch):
    monkeypatch.setattr("pyweb.services.time.monotonic", lambda: 10)
    limiter = RateLimiter(3, 5, max_keys=1)
    limiter.allow("a")
    assert limiter.preview_permits({"b": 1})["capacity_exceeded"]
    monkeypatch.setattr("pyweb.services.time.monotonic", lambda: 15)
    assert limiter.preview_permits({"b": 1})["allowed"]

@pytest.mark.parametrize("permits", [{}, {"a": True}, {"a": 0}, {"": 1}, []])
def test_invalid_preview(permits):
    with pytest.raises(ValueError):
        RateLimiter(3, 5).preview_permits(permits)
