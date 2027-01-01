from pyweb.services import RateLimiter


def test_batch_preflight_never_consumes_permits():
    limiter = RateLimiter(limit=2, seconds=60, max_keys=2)
    assert limiter.can_allow_many_keys({"a": 2, "b": 1})
    assert limiter.hits == {}
    assert limiter.permit_many_keys({"a": 1})
    assert limiter.can_allow_many_keys({"a": 1, "b": 2})
    assert not limiter.can_allow_many_keys({"a": 2})
    assert not limiter.can_allow_many_keys({"b": 1, "c": 1})
    assert limiter.remaining("a") == 1
    assert limiter.permit_many_keys({"a": 1, "b": 2})
    assert not limiter.can_allow_many_keys({"a": 1})
