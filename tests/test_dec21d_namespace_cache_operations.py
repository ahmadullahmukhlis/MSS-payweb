from pyweb.cache_namespace_service_adapter import NamespacedCache

def test_add():
    from pyweb.services import Cache
    c=NamespacedCache(Cache(),'tenant')
    c.put('a',4,60)
    assert c.add('b',2) and c.get('b')==2

def test_pull():
    from pyweb.services import Cache
    c=NamespacedCache(Cache(),'tenant')
    c.put('a',4,60)
    assert c.pull('a')==4 and not c.contains('a')

def test_replace():
    from pyweb.services import Cache
    c=NamespacedCache(Cache(),'tenant')
    c.put('a',4,60)
    assert c.replace('a',8) and c.get('a')==8

def test_ttl():
    from pyweb.services import Cache
    c=NamespacedCache(Cache(),'tenant')
    c.put('a',4,60)
    assert c.ttl('a')>0

def test_touch():
    from pyweb.services import Cache
    c=NamespacedCache(Cache(),'tenant')
    c.put('a',4,60)
    assert c.touch('a',120) and c.ttl('a')>60

def test_increment():
    from pyweb.services import Cache
    c=NamespacedCache(Cache(),'tenant')
    c.put('a',4,60)
    assert c.increment('a',2)==6

def test_decrement():
    from pyweb.services import Cache
    c=NamespacedCache(Cache(),'tenant')
    c.put('a',4,60)
    assert c.decrement('a',2)==2

def test_has_many():
    from pyweb.services import Cache
    c=NamespacedCache(Cache(),'tenant')
    c.put('a',4,60)
    assert c.has_many(['a','b'])=={'a':True,'b':False}

def test_compare_and_swap():
    from pyweb.services import Cache
    c=NamespacedCache(Cache(),'tenant')
    c.put('a',4,60)
    assert c.compare_and_swap('a',4,9) and c.get('a')==9

def test_compare_and_delete():
    from pyweb.services import Cache
    c=NamespacedCache(Cache(),'tenant')
    c.put('a',4,60)
    assert c.compare_and_delete('a',4) and not c.contains('a')
