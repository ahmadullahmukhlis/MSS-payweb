import pytest
from pyweb.advanced import Metrics

def test_invalid_durations_do_not_contaminate_metrics():
    metrics=Metrics()
    for duration in (True,-1,float("inf"),float("nan")):
        with pytest.raises(ValueError):metrics.record("/","GET",200,duration)
    assert metrics.snapshot()==[]
    metrics.record("/","GET",200,0.25)
    assert metrics.snapshot()[0]["duration_seconds"]==0.25
