import pytest
from pyweb.framework_latency_benchmark_harness import benchmark

def test_samples():
    ticks=iter([0,1000000,1000000,3000000,3000000,6000000])
    calls=[]
    result=benchmark(lambda:calls.append(1),iterations=3,warmup=1,clock=lambda:next(ticks))
    assert len(calls)==4
    assert result=={"iterations":3,"mean_ms":2,"p50_ms":2,"p95_ms":3,"p99_ms":3,"max_ms":3}
    with pytest.raises(ValueError):benchmark(lambda:None,iterations=0)
