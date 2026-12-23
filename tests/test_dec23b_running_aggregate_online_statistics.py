from pyweb.collection_running_aggregates import *

def test_running_variance():
    assert running_variance([1,3])==[0,1]

def test_running_stddev():
    assert running_stddev([1,3])==[0,1]

def test_running_distinct():
    assert running_distinct([1,1,2])==[1,1,2]

def test_running_range():
    assert running_range([3,1,4])==[0,2,3]

def test_running_weighted_mean():
    assert running_weighted_mean([1,3],[1,3])==[1,2.5]

def test_running_rate():
    assert running_rate([1,1],[2,2])==[.5,.5]

def test_running_drawdown():
    assert running_drawdown([10,5,20])==[0,.5,0]

def test_running_streak():
    assert running_streak([1,1,0,1])==[1,2,0,1]

def test_exponential_moving_mean():
    assert exponential_moving_mean([2,4,6],.5)==[2,3,4.5]

def test_running_zscore():
    assert running_zscore([1,3])==[0,1]
