from pyweb.cache_hit_statistics import CacheStatistics

def test_record_many():
    s=CacheStatistics(3,1)
    assert s.record_many([True,False])==CacheStatistics(4,2)

def test_combine():
    s=CacheStatistics(3,1)
    assert CacheStatistics.combine([s,s])==CacheStatistics(6,2)

def test_delta():
    s=CacheStatistics(3,1)
    assert s.delta(CacheStatistics(1,0))==CacheStatistics(2,1)

def test_hit_percent():
    s=CacheStatistics(3,1)
    assert s.hit_percent()==75

def test_miss_percent():
    s=CacheStatistics(3,1)
    assert s.miss_percent()==25

def test_meets_target():
    s=CacheStatistics(3,1)
    assert s.meets_target(.75) and not s.meets_target(.75,min_samples=5)

def test_additional_hits():
    s=CacheStatistics(3,1)
    assert s.additional_hits(.8)==1

def test_as_dict():
    s=CacheStatistics(3,1)
    assert s.as_dict()=={'hits':3,'misses':1,'total':4,'hit_rate':.75}

def test_from_dict():
    s=CacheStatistics(3,1)
    assert CacheStatistics.from_dict({'hits':3,'misses':1})==s

def test_compare():
    s=CacheStatistics(3,1)
    assert s.compare(CacheStatistics(1,1))==1
