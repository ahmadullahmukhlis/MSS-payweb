import pytest
from fastapi import HTTPException
from pyweb.services import RateLimiter
from pyweb.reactive_action_rate_policy import throttle_action

def test_limit():
    @throttle_action(RateLimiter(1,60),lambda user:user,"save")
    def save(user): return user
    assert save("a")=="a"
    with pytest.raises(HTTPException) as exc: save("a")
    assert exc.value.status_code==429
    assert save("b")=="b"
    with pytest.raises(HTTPException) as exc: save(None)
    assert exc.value.status_code==401
