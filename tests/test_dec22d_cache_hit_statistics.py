from pyweb.cache_hit_statistics import *

def test_feature_1():
    R=[(0,CacheStatistics()),(2,CacheStatistics(2,1))]
    assert observation_timestamp(1)==1

def test_feature_2():
    R=[(0,CacheStatistics()),(2,CacheStatistics(2,1))]
    assert observation_inventory(R)==tuple(R)

def test_feature_3():
    R=[(0,CacheStatistics()),(2,CacheStatistics(2,1))]
    assert observation_intervals(R)[0][2]==CacheStatistics(2,1)

def test_feature_4():
    R=[(0,CacheStatistics()),(2,CacheStatistics(2,1))]
    assert len(observation_window(R,0,2))==1

def test_feature_5():
    R=[(0,CacheStatistics()),(2,CacheStatistics(2,1))]
    assert observation_window_stats(R,0,2).total==3

def test_feature_6():
    R=[(0,CacheStatistics()),(2,CacheStatistics(2,1))]
    assert observation_throughput(R,0,2)==1.5

def test_feature_7():
    R=[(0,CacheStatistics()),(2,CacheStatistics(2,1))]
    assert observation_slo(R,0,2,.5)['ready']

def test_feature_8():
    R=[(0,CacheStatistics()),(2,CacheStatistics(2,1))]
    assert observation_regressions(R,.9)==((0,2),)

def test_feature_9():
    R=[(0,CacheStatistics()),(2,CacheStatistics(2,1))]
    assert observation_peak_interval(R)[1]==2

def test_feature_10():
    R=[(0,CacheStatistics()),(2,CacheStatistics(2,1))]
    assert observation_documents(R)[0]['hits']==2
