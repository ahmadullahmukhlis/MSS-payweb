from pyweb.cache_bulk_read_through import BulkCache

def test_has_all():
    from pyweb.services import Cache
    c=BulkCache(Cache())
    c.put_many({'a':1})
    assert c.has_all(['a']) and not c.has_all(['b'])

def test_has_any():
    from pyweb.services import Cache
    c=BulkCache(Cache())
    c.put_many({'a':1})
    assert c.has_any(['a','b'])

def test_cached_count():
    from pyweb.services import Cache
    c=BulkCache(Cache())
    c.put_many({'a':1})
    assert c.cached_count(['a','b'])==1

def test_get_cached():
    from pyweb.services import Cache
    c=BulkCache(Cache())
    c.put_many({'a':1})
    assert c.get_cached('b',9)==9

def test_load_in_chunks():
    from pyweb.services import Cache
    c=BulkCache(Cache())
    c.put_many({'a':1})
    assert c.load_in_chunks(['a','b'],lambda ks:{k:2 for k in ks},chunk_size=1)=={'a':1,'b':2}

def test_touch_many():
    from pyweb.services import Cache
    c=BulkCache(Cache())
    c.put_many({'a':1})
    assert c.touch_many(['a'])=={'a':True}

def test_pull_many():
    from pyweb.services import Cache
    c=BulkCache(Cache())
    c.put_many({'a':1})
    assert c.pull_many(['a','b'])=={'a':1,'b':None}

def test_ttl_many():
    from pyweb.services import Cache
    c=BulkCache(Cache())
    c.put_many({'a':1})
    assert 'a' in c.ttl_many(['a'])

def test_add_many():
    from pyweb.services import Cache
    c=BulkCache(Cache())
    c.put_many({'a':1})
    assert c.add_many({'a':3,'b':4})=={'a':False,'b':True}

def test_replace_many():
    from pyweb.services import Cache
    c=BulkCache(Cache())
    c.put_many({'a':1})
    assert c.replace_many({'a':3,'b':4})=={'a':True,'b':False}
