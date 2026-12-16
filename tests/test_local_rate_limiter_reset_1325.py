from pyweb.services import RateLimiter

def test_clear_resets_only_selected_key():
    limiter=RateLimiter(1,60)
    assert limiter.allow("a")
    assert limiter.allow("b")
    assert not limiter.allow("a")
    assert limiter.clear("a")
    assert not limiter.clear("missing")
    assert limiter.allow("a")
    assert not limiter.allow("b")
