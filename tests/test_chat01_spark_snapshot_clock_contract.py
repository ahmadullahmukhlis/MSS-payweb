import pytest
from pyweb.spark_entitlements import SaaSPlans
from pyweb.spark_snapshots import CachedPlans

def test_clock_callable():
    with pytest.raises(ValueError):
        CachedPlans(None,object.__new__(SaaSPlans),clock=None)

@pytest.mark.parametrize("value",[True,-1,float("nan"),float("inf"),10**20])
def test_invalid_clock(value):
    cache=CachedPlans(None,object.__new__(SaaSPlans),clock=lambda:value)
    with pytest.raises(ValueError):
        cache._stamp()

def test_timestamp():
    cache=CachedPlans(None,object.__new__(SaaSPlans),clock=lambda:1.5)
    assert cache._stamp()==1500000
