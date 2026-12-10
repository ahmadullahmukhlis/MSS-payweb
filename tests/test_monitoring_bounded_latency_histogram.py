import pytest
from pyweb.monitoring_bounded_latency_histogram import LatencyHistogram
def test_histogram():
    h=LatencyHistogram((1,2))
    for v in (0.5,1,1.5,3):h.observe(v)
    assert h.snapshot()=={"bounds":[1,2],"cumulative_counts":[2,3,4],"count":4,"sum_seconds":6}
    with pytest.raises(ValueError):h.observe(float("nan"))
