import pytest
from pyweb.queue_latency_summary import summarize_latency
def test_summary():
    assert summarize_latency([]).count==0
    s=summarize_latency([3,1,2])
    assert (s.minimum,s.maximum)==(1,3)
    assert s.mean==2
    assert s.p95==3
    with pytest.raises(ValueError): summarize_latency([-1])
    with pytest.raises(ValueError): summarize_latency([1,2],limit=1)
