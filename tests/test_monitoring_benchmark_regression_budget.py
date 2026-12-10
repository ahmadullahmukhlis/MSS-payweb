import pytest
from pyweb.monitoring_benchmark_regression_budget import benchmark,require_budget
def test_benchmark():
    ticks=iter([0,1,2,4,5,8])
    result=benchmark(lambda:None,samples=3,warmup=0,clock=lambda:next(ticks))
    assert result=={"samples":3,"median_seconds":2,"p95_seconds":3}
    with pytest.raises(AssertionError):require_budget(result,2)
