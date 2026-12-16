import pytest
from pyweb.distributed import SharedRateLimiter

def test_shared_limiter_rejects_invalid_settings():
    for options in ({"limit":True},{"seconds":1.5},{"namespace":""},{"namespace":"a\x00"}):
        with pytest.raises(ValueError):SharedRateLimiter(None,**options)
    assert SharedRateLimiter(None,limit=2,seconds=60,namespace="tenant").limit==2
