from pyweb.collection_weighted_statistics import *

def test_weighted_total():
    assert weighted_total([2,4],[1,3]) == 14


def test_weighted_mean():
    assert weighted_mean([2,4],[1,3]) == 3.5


def test_weighted_variance():
    assert weighted_variance([2,4],[1,3]) == 0.75


def test_weighted_stddev():
    assert weighted_stddev([2,4],[1,1]) == 1


def test_weighted_quantile():
    assert weighted_quantile([2,4],[1,3],0.5) == 4


def test_weighted_median():
    assert weighted_median([2,4],[1,3]) == 4


def test_weighted_normalize():
    assert weighted_normalize([2,4],[1,3]) == [(2,0.25),(4,0.75)]


def test_weighted_effective_size():
    assert weighted_effective_size([2,4],[1,1]) == 2


def test_weighted_min():
    assert weighted_min([1,2],[0,1]) == 2


def test_weighted_max():
    assert weighted_max([1,2],[1,0]) == 1
