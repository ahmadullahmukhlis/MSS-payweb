from pyweb.monitoring_histogram_merge import *
A={"bounds":[1,2],"cumulative_counts":[1,2,3],"count":3,"sum_seconds":5}
B={"bounds":[1,2],"cumulative_counts":[2,4,6],"count":6,"sum_seconds":10}

def test_histogram_validate():
    assert histogram_validate(A)==A

def test_histogram_snapshot_delta():
    assert histogram_snapshot_delta(A,B)==A

def test_histogram_interval_mean():
    assert histogram_interval_mean(A,B)==5/3

def test_histogram_interval_quantile():
    assert histogram_interval_quantile(A,B,.5)==2

def test_histogram_snapshot_fraction():
    assert histogram_snapshot_fraction(A,2)==2/3

def test_histogram_snapshot_overflow():
    assert histogram_snapshot_overflow(A)==1

def test_histogram_interval_series():
    assert histogram_interval_series([A,B])==(A,)

def test_histogram_snapshot_gate():
    assert histogram_snapshot_gate(A,bound=2,target=.5)["ready"]

def test_histogram_compare():
    assert histogram_compare(A,B,bound=2)["delta"]==0

def test_histogram_merge_groups():
    assert histogram_merge_groups({"worker":[A,A]})=={"worker":B}
