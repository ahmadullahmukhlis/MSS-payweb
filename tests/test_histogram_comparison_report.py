import pytest
from pyweb.collection_histogram_buckets import bucket_snapshot, bucket_snapshot_compare

def test_distribution_shift():
    a = bucket_snapshot([10], [3, 1])
    b = bucket_snapshot([10], [1, 3])
    report = bucket_snapshot_compare(a, b)
    assert report["total_change"] == 0
    assert report["distribution_distance"] == .5
    assert report["buckets"][0]["count_change"] == -2
    assert report["buckets"][1]["share_change"] == .5

def test_empty_baseline():
    report = bucket_snapshot_compare(bucket_snapshot([10], [0, 0]), bucket_snapshot([10], [1, 2]))
    assert report["relative_total_change"] is None
    assert report["distribution_distance"] is None
    assert report["buckets"][0]["share_change"] is None

def test_incompatible_edges():
    with pytest.raises(ValueError):
        bucket_snapshot_compare(bucket_snapshot([10], [1, 2]), bucket_snapshot([20], [1, 2]))
