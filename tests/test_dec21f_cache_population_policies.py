from pyweb.cache_selective_population import PopulationResult
from pyweb.cache_selective_population import ttl_fixed,ttl_non_null,ttl_by_value,ttl_by_key,ttl_minimum,population_report,population_misses,require_stored,population_ratio,warm_selected

def test_ttl_fixed():
    assert ttl_fixed(10)('a',None)==10

def test_ttl_non_null():
    assert ttl_non_null(10)('a',None) is None

def test_ttl_by_value():
    assert ttl_by_value(lambda v:v>0,10)('a',1)==10

def test_ttl_by_key():
    assert ttl_by_key({'a':10})('b',1) is None

def test_ttl_minimum():
    assert ttl_minimum(ttl_fixed(10),ttl_fixed(5))('a',1)==5

def test_population_report():
    assert population_report(PopulationResult({'a':1},('a',),(),()))['hits']==1

def test_population_misses():
    assert population_misses(PopulationResult({'a':1,'b':2},('a',),('b',),()))==('b',)

def test_require_stored():
    assert require_stored(PopulationResult({},(),(),())).values=={}

def test_population_ratio():
    assert population_ratio(PopulationResult({'a':1,'b':2},('a',),('b',),()))==.5

def test_warm_selected():
    assert warm_selected(type('C',(),{'get':lambda s,k,d:d,'put':lambda *a:None})(),['a'],lambda ks:{'a':1}).stored==('a',)
