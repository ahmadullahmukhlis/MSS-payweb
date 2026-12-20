import pytest
from pyweb import distributed_cache_operation_observer as m
def rows():return [{"operation":"get","status":"completed","seconds":1},{"operation":"put","status":"failed","seconds":3}]

def test_validate_record():
    with pytest.raises(ValueError):m.validate_record({**rows()[0],"seconds":-1})

def test_validate_records():
    assert len(m.validate_records(rows()))==2

def test_operation_counts():
    assert m.operation_counts(rows())=={"get":1,"put":1}

def test_failure_counts():
    assert m.failure_counts(rows())=={"put":1}

def test_mean_latency():
    assert m.mean_latency(rows())==2

def test_percentile_latency():
    assert m.percentile_latency(rows(),95)==3

def test_slow_operations():
    assert len(m.slow_operations(rows(),2))==1

def test_observation_report():
    assert m.observation_report(rows())["failure_ratio"]==.5

def test_per_operation_reports():
    assert m.per_operation_reports(rows())["put"]["failure_ratio"]==1

def test_CacheRecorder():
    r=m.CacheRecorder(1);r(rows()[0]);r(rows()[1]);assert r.report()["dropped"]==1
