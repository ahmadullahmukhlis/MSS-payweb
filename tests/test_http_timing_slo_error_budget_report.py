import pytest
from pyweb.http_request_timing_middleware import timing_error_budget

def test_error_budget():
    good={"method":"GET","route":"/items","status":200,"completed":True,"elapsed_ms":10}
    rows=[good]*9+[{**good,"status":503}]
    report=timing_error_budget(rows,maximum_ms=10,target=.9)
    assert report["bad"]==1 and report["allowed_bad"]==1
    assert report["burn_rate"]==1 and not report["exceeded"]
    assert timing_error_budget(rows,maximum_ms=9,target=.9)["exceeded"]
    assert timing_error_budget([],maximum_ms=10,target=1)["burn_rate"] is None
    with pytest.raises(ValueError):timing_error_budget(rows,maximum_ms=10,target=0)
