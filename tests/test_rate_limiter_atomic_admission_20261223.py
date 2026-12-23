
import pytest
from pyweb.services import RateLimiter

def test_atomic_admission():
    limiter=RateLimiter(3,60,max_keys=5)
    assert limiter.permit_many_keys({"a":2,"b":1})
    assert limiter.allow_all_keys(["a","b"])
    assert not limiter.permit_many_keys({"a":1,"c":1})
    assert limiter.attempt_counts(["a","b","c"])=={"a":3,"b":2,"c":0}
    assert limiter.attempt_many_keys({"c":1},lambda:"ok")== (True,"ok")
    assert not limiter.can_allow("a")
    assert limiter.saturated_keys()==("a",)
    assert limiter.remaining_capacity()==2
    assert 0<limiter.next_permit_delay("a",2)<=60
    assert limiter.next_permit_delay("a",4) is None
    assert limiter.utilization("b")==pytest.approx(2/3)
    assert limiter.capacity_report()=={"active_keys":3,"available_keys":2,"recorded_attempts":6,"saturated_keys":1}

def test_invalid_permits():
    limiter=RateLimiter(2,60)
    with pytest.raises(ValueError):
        limiter.permit_many_keys({"a":True})
    assert limiter.attempts("a")==0
