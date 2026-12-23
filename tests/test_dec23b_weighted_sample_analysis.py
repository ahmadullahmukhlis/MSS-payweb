from pyweb.collection_weighted_statistics import *

def test_weighted_covariance():
    assert weighted_covariance([1,3],[2,6],[1,1])==2

def test_weighted_correlation():
    assert weighted_correlation([1,3],[2,6],[1,1])==1

def test_weighted_linear_fit():
    assert weighted_linear_fit([1,3],[3,7],[1,1])=={"slope":2,"intercept":1}

def test_weighted_mean_absolute_error():
    assert weighted_mean_absolute_error([1,3],[2,5],[1,1])==1.5

def test_weighted_root_mean_square():
    assert weighted_root_mean_square([3,3],[1,2])==3

def test_weighted_cdf():
    assert weighted_cdf([1,3],[1,3],2)==.25

def test_weighted_trimmed_mean():
    assert weighted_trimmed_mean([0,10,20],[1,2,1],.25)==10

def test_weighted_quantiles():
    assert weighted_quantiles([1,2],[1,1],[0,1])==(1,2)

def test_weighted_range():
    assert weighted_range([1,5,9],[1,1,0])==4

def test_weighted_summary():
    assert weighted_summary([1,3],[1,1])["mean"]==2
