from pyweb.cache_hit_statistics import CacheStatistics

from pyweb.cache_hit_statistics import statistics_inventory, statistics_global, statistics_rates, statistics_below_target, statistics_low_samples, statistics_rank, statistics_fleet_delta, statistics_documents, statistics_from_documents, statistics_slo_report

def test_statistics_inventory():
    s=CacheStatistics(3,1)
    assert statistics_inventory({'a':s})=={'a':s}


def test_statistics_global():
    s=CacheStatistics(3,1)
    assert statistics_global({'a':s,'b':s})==CacheStatistics(6,2)


def test_statistics_rates():
    s=CacheStatistics(3,1)
    assert statistics_rates({'a':s})=={'a':.75}


def test_statistics_below_target():
    s=CacheStatistics(3,1)
    assert statistics_below_target({'a':s},.8)==('a',)


def test_statistics_low_samples():
    s=CacheStatistics(3,1)
    assert statistics_low_samples({'a':s},5)==('a',)


def test_statistics_rank():
    s=CacheStatistics(3,1)
    assert statistics_rank({'a':s,'b':CacheStatistics(1,1)})==('a','b')


def test_statistics_fleet_delta():
    s=CacheStatistics(3,1)
    assert statistics_fleet_delta({'a':s},{'a':CacheStatistics(4,2)})=={'a':CacheStatistics(1,1)}


def test_statistics_documents():
    s=CacheStatistics(3,1)
    assert statistics_documents({'a':s})=={'a':{'hits':3,'misses':1}}


def test_statistics_from_documents():
    s=CacheStatistics(3,1)
    assert statistics_from_documents(statistics_documents({'a':s}))=={'a':s}


def test_statistics_slo_report():
    s=CacheStatistics(3,1)
    assert statistics_slo_report({'a':s},.8)['below_target']==('a',)
