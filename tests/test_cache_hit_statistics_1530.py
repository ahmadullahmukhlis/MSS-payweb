import pytest
from pyweb.cache_hit_statistics import CacheStatistics
def test_stats():
    assert CacheStatistics().hit_rate is None
    assert CacheStatistics(3,1).total==4
    assert CacheStatistics(3,1).hit_rate==.75
    assert CacheStatistics(1,2).merge(CacheStatistics(3,4))==CacheStatistics(4,6)
    with pytest.raises(ValueError): CacheStatistics(-1,0)
