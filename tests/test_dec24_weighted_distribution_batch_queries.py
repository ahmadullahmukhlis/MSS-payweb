from itertools import repeat
import pytest
from pyweb.collection_weighted_statistics import (
    weighted_quantiles,weighted_quantile,weighted_cdf_many,weighted_interval_mass,
)

def test_quantiles_single_pass_preserve_request_order():
    assert weighted_quantiles(iter([5,1,3,9]),iter([2,1,1,0]),[1,0,.5,.25,.5])==(5,1,3,1,3)
    assert weighted_quantile([1,2],[1e16,1],1)==2

def test_cdf_and_interval_mass_with_duplicates():
    assert weighted_cdf_many([3,1,1,8],[2,1,1,0],[3,0,1,2,99])==(1,0,.5,.5,1)
    assert weighted_interval_mass([3,1,1,8],[2,1,1,0],1,1)==.5
    assert weighted_interval_mass([3,1,1,8],[2,1,1,0],2,2)==0
    assert weighted_interval_mass([1,2],[1e16,1],2,2)>0

def test_bounded_iterables_and_invalid_policy():
    with pytest.raises(ValueError):weighted_quantiles(repeat(1),repeat(1),[.5],maximum=10)
    with pytest.raises(ValueError):weighted_quantiles([1,2],[1],[.5])
    for q in (True,float("nan"),-1,2):
        with pytest.raises(ValueError):weighted_quantiles([1],[1],[q])
    for weights in ([0],[float("inf")],[-1],[True]):
        with pytest.raises(ValueError):weighted_cdf_many([1],weights,[1])
    with pytest.raises(ValueError):weighted_quantiles([1,2],[1e308,1e308],[.5])
    with pytest.raises(ValueError):weighted_interval_mass([1],[1],2,1)

def test_invalid_quantile_preflight():
    def source():
        pytest.fail("Invalid policy consumed input")
        yield 1
    with pytest.raises(ValueError):weighted_quantiles(source(),source(),[float("nan")])
