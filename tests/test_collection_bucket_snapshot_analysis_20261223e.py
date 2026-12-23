import pytest
from pyweb import collection_histogram_buckets as m
@pytest.fixture
def snapshot():return {'edges':(10,20),'counts':(2,3,1)}

def test_bucket_snapshot(snapshot):
    assert m.bucket_snapshot([10,20],[2,3,1])==snapshot

def test_bucket_capture(snapshot):
    assert m.bucket_capture([1,2,10,11,15,30],[10,20])==snapshot

def test_bucket_snapshot_total(snapshot):
    assert m.bucket_snapshot_total(snapshot)==6

def test_bucket_snapshot_distribution(snapshot):
    assert m.bucket_snapshot_distribution(snapshot)==(2/6,.5,1/6)

def test_bucket_snapshot_delta(snapshot):
    assert m.bucket_snapshot_delta(snapshot,snapshot)['counts']==(0,0,0)

def test_bucket_snapshot_merge(snapshot):
    assert m.bucket_snapshot_merge(snapshot,snapshot)['counts']==(4,6,2)

def test_bucket_quantile_interval(snapshot):
    assert m.bucket_quantile_interval(snapshot,.5)==(10,20)

def test_bucket_snapshot_coarsen(snapshot):
    assert m.bucket_snapshot_coarsen(snapshot,[20])['counts']==(5,1)

def test_bucket_threshold_fraction(snapshot):
    assert m.bucket_threshold_fraction(snapshot,20)==1/6

def test_bucket_snapshot_report(snapshot):
    assert m.bucket_snapshot_report(snapshot)['median_interval']==(10,20)
