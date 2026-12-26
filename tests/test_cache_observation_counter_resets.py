from pyweb.cache_hit_statistics import CacheStatistics,observation_reset_report

def test_reset_is_not_counted():
    result=observation_reset_report([(0,CacheStatistics(2,1)),(1,CacheStatistics(5,2)),
                                     (2,CacheStatistics(1,0)),(3,CacheStatistics(4,2))])
    assert result["observed"]["hits"]==6
    assert result["observed"]["misses"]==3
    assert result["resets"]==[{"start":1,"end":2,"hits_reset":True,"misses_reset":True}]
    assert not result["complete"]

def test_empty():
    assert observation_reset_report([])["complete"]
