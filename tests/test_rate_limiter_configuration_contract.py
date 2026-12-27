import pytest
from pyweb.services import RateLimiter

@pytest.mark.parametrize("limit,seconds,capacity", [
    (0, 60, 10), (-1, 60, 10), (True, 60, 10),
    (1, 0, 10), (1, -1, 10), (1, float("nan"), 10),
    (1, float("inf"), 10), (1, True, 10),
    (1, 60, 0), (1, 60, True),
])
def test_invalid_configuration(limit, seconds, capacity):
    with pytest.raises(ValueError):
        RateLimiter(limit, seconds, max_keys=capacity)

def test_valid_fractional_window_and_capacity(monkeypatch):
    import pyweb.services as services
    clock = [10.0]
    monkeypatch.setattr(services.time, "monotonic", lambda: clock[0])
    limiter = RateLimiter(1, 0.5, max_keys=1)
    assert limiter.allow("first")
    assert not limiter.allow("second")
    assert limiter.retry_after("first") == 1
    clock[0] += 0.5
    assert limiter.allow("second")
