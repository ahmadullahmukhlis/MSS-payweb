from pyweb.cache_selective_population import PopulationResult,ttl_fixed,ttl_non_null
class Fake:
    def get(self,k,d): return d
    def put(self,k,v,ttl): pass

from pyweb.cache_selective_population import ttl_ceiling, ttl_floor, ttl_if_key, ttl_first, ttl_size_limit, population_validate, population_merge, population_project, population_batches, population_admission_report

def test_ttl_ceiling():
    result=PopulationResult({'x':1},(),('x',),())
    assert ttl_ceiling(ttl_fixed(120),60)('x',1)==60


def test_ttl_floor():
    result=PopulationResult({'x':1},(),('x',),())
    assert ttl_floor(ttl_fixed(30),60)('x',1)==60


def test_ttl_if_key():
    result=PopulationResult({'x':1},(),('x',),())
    assert ttl_if_key(lambda k:k=='x',60)('y',1) is None


def test_ttl_first():
    result=PopulationResult({'x':1},(),('x',),())
    assert ttl_first(ttl_non_null(30),ttl_fixed(60))('x',None)==60


def test_ttl_size_limit():
    result=PopulationResult({'x':1},(),('x',),())
    assert ttl_size_limit(ttl_fixed(60),len,2)('x','abc') is None


def test_population_validate():
    result=PopulationResult({'x':1},(),('x',),())
    assert population_validate(result) is result


def test_population_merge():
    result=PopulationResult({'x':1},(),('x',),())
    assert population_merge(result).values=={'x':1}


def test_population_project():
    result=PopulationResult({'x':1},(),('x',),())
    assert population_project(result,[]).values=={}


def test_population_batches():
    result=PopulationResult({'x':1},(),('x',),())
    assert population_batches(Fake(),['a','b'],lambda keys:{k:1 for k in keys},ttl_fixed(60),batch_size=1).stored==('a','b')


def test_population_admission_report():
    result=PopulationResult({'x':1},(),('x',),())
    assert population_admission_report(result)['admission_rate']==1
