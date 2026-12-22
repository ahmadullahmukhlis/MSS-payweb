from pyweb.collection_histogram_buckets import *

def test_bucket_index():
    assert bucket_index(5,[0,5,10]) == 2


def test_bucket_counts():
    assert bucket_counts([-1,0,5,10],[0,5,10]) == [1,1,1,1]


def test_bucket_labels():
    assert bucket_labels([0,5]) == [(None,0),(0,5),(5,None)]


def test_bucket_histogram():
    assert bucket_histogram([1,4],[2]) == {(None,2):1,(2,None):1}


def test_bucket_frequencies():
    assert bucket_frequencies([1,4],[2]) == [0.5,0.5]


def test_bucket_cumulative():
    assert bucket_cumulative([1,4],[2]) == [1,2]


def test_bucket_mode():
    assert bucket_mode([1,1,4],[2]) == (None,2)


def test_bucket_nonempty():
    assert bucket_nonempty([1],[2]) == {(None,2):1}


def test_bucket_groups():
    assert bucket_groups([4,1],[2]) == [[1],[4]]


def test_bucket_merge():
    assert bucket_merge([1,2],[3,4]) == [4,6]
