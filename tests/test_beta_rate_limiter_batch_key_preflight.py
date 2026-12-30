import pytest
from pyweb.services import RateLimiter


def test_batch_keys_validate_before_clearing_any_permits():
    limiter=RateLimiter(2,60)
    assert limiter.allow("account")
    for keys in (["account",[]],["account",{}],["account","account"],["account"]*501):
        for helper in (limiter.clear_many,limiter.remaining_many):
            with pytest.raises(ValueError,match="Invalid key selection"):
                helper(keys)
        assert limiter.remaining("account")==1
    assert limiter.remaining_many(["account",("tenant",1)])=={"account":1,("tenant",1):2}
    assert limiter.clear_many(["account"])==1
    assert limiter.remaining("account")==2
    assert limiter.remaining_many([])=={}
    assert limiter.clear_many([])==0
