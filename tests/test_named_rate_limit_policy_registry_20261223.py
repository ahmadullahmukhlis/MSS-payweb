
import pytest
from pyweb.named_rate_limits import NamedRateLimits
from pyweb.services import RateLimiter

def test_policy_registry():
    limiter=RateLimiter(2,60)
    identity=lambda request:"user"
    p=NamedRateLimits().register_many({"one":(limiter,identity),"two":(limiter,identity)})
    assert p.count()==2
    assert p.require_names(["one"])==("one",)
    assert p.missing(["one","missing"])==("missing",)
    assert p.keys_for(["one","two"],"user")["one"]!=p.keys_for(["one","two"],"user")["two"]
    assert set(p.decisions({"one":"user","two":"user"}))=={"one","two"}
    clone=p.clone()
    p.replace("one",RateLimiter(1,60),identity)
    assert p.forget_many(["two"])==("two",)
    assert clone.count()==2
    assert p.clear()==1
    with pytest.raises(KeyError):
        p.require_names(["one"])
    with pytest.raises(ValueError):
        clone.register_many({"one":(limiter,identity),"new":(limiter,identity)})
    assert not clone.has("new")
