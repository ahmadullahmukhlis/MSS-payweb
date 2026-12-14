import pytest
from pyweb.horizon_alerts import AlertPolicy,evaluate

def test_thresholds_and_sample_floor():
    data={"points":[{"done":60,"failed":10,"retried":30}],"average_runtime_ms":30000}
    assert evaluate(data)["alerts"]==["failure-rate","retry-rate","average-runtime"]
    assert evaluate(data,AlertPolicy(minimum_attempts=101))["alerts"]==[]
    assert evaluate({"points":[],"average_runtime_ms":None})["attempts"]==0

def test_reject_invalid_policy():
    with pytest.raises(ValueError): AlertPolicy(failure_percent=0)
