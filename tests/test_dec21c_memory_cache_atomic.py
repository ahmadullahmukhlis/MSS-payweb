from pyweb.services import Cache

def test_active_keys():
    cache=Cache()
    cache.put('a',1)
    cache.put('b',None)
    assert cache.active_keys(prefix='a')==('a',)

def test_active_count():
    cache=Cache()
    cache.put('a',1)
    cache.put('b',None)
    assert cache.active_count()==2

def test_expired_count():
    cache=Cache()
    cache.put('a',1)
    cache.put('b',None)
    assert cache.expired_count()==0

def test_present_keys():
    cache=Cache()
    cache.put('a',1)
    cache.put('b',None)
    assert cache.present_keys(['a','b','c'])==('a','b')

def test_missing_keys():
    cache=Cache()
    cache.put('a',1)
    cache.put('b',None)
    assert cache.missing_keys(['a','b','c'])==('c',)

def test_ttl_many():
    cache=Cache()
    cache.put('a',1)
    cache.put('b',None)
    assert cache.ttl_many(['a','c'])['c'] is None

def test_compare_and_swap():
    cache=Cache()
    cache.put('a',1)
    cache.put('b',None)
    assert cache.compare_and_swap('a',1,2) and cache.get('a')==2

def test_compare_and_delete():
    cache=Cache()
    cache.put('a',1)
    cache.put('b',None)
    assert cache.compare_and_delete('b',None) and not cache.has('b')

def test_pull_many():
    cache=Cache()
    cache.put('a',1)
    cache.put('b',None)
    assert cache.pull_many(['a','c'],0)=={'a':1,'c':0} and not cache.has('a')

def test_forget_prefix():
    cache=Cache()
    cache.put('a',1)
    cache.put('b',None)
    assert cache.forget_prefix('a')==1 and not cache.has('a')
