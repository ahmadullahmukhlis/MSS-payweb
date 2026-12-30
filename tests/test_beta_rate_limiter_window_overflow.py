import pytest
from pyweb.services import RateLimiter


@pytest.mark.parametrize("seconds",[10**1000,-10**1000,0,True,float("inf"),float("nan")])
def test_invalid_rate_limit_window_has_consistent_error(seconds):
    with pytest.raises(ValueError,match="Invalid rate limit window"):
        RateLimiter(2,seconds)


def test_valid_rate_limit_retains_permit_semantics():
    limiter=RateLimiter(2,60)
    assert limiter.allow("account")
    assert limiter.allow("account")
    assert not limiter.allow("account")
    assert limiter.remaining("account")==0
    assert limiter.clear("account")
    assert limiter.remaining("account")==2
