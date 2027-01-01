import pytest
from pyweb.services import RateLimiter


def test_inspect_keys(monkeypatch):
    clock = [100.0]
    monkeypatch.setattr("pyweb.services.time.monotonic", lambda: clock[0])
    limiter = RateLimiter(2, 10, max_keys=1)
    assert limiter.allow("a")
    assert limiter.inspect_keys(["a", "b"]) == {
        "a": {"attempts": 1, "remaining": 1},
        "b": {"attempts": 0, "remaining": 0}}
    clock[0] = 110.0
    assert limiter.inspect_keys(["a"]) == {"a": {"attempts": 0, "remaining": 2}}
    assert len(limiter.hits["a"]) == 1
    with pytest.raises(ValueError):
        limiter.inspect_keys(["a", "a"])
