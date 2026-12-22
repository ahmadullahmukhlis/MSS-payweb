from pyweb.collection_running_aggregates import *

def test_running_sum():
    assert running_sum([1,2,3]) == [1,3,6]


def test_running_product():
    assert running_product([2,3,4]) == [2,6,24]


def test_running_min():
    assert running_min([3,1,2]) == [3,1,1]


def test_running_max():
    assert running_max([1,3,2]) == [1,3,3]


def test_running_mean():
    assert running_mean([2,4,6]) == [2,3,4]


def test_rolling_sum():
    assert rolling_sum([1,2,3],2) == [3,5]


def test_rolling_mean():
    assert rolling_mean([1,2,3],2) == [1.5,2.5]


def test_running_count():
    assert running_count([0,1,2]) == [0,1,2]


def test_running_delta():
    assert running_delta([2,5,4]) == [3,-1]


def test_running_share():
    assert running_share([1,3]) == [0.25,1]
