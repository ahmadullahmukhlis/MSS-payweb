from pyweb.cache_stale_refresh_policy import StaleCache

def test_state():
    from pyweb.services import Cache
    now=[100];c=StaleCache(Cache(),clock=lambda:now[0]);c.put('a',1,fresh_seconds=10,stale_seconds=20)
    assert c.state('a')=='fresh'

def test_has():
    from pyweb.services import Cache
    now=[100];c=StaleCache(Cache(),clock=lambda:now[0]);c.put('a',1,fresh_seconds=10,stale_seconds=20)
    assert c.has('a') and not c.has('missing')

def test_fresh():
    from pyweb.services import Cache
    now=[100];c=StaleCache(Cache(),clock=lambda:now[0]);c.put('a',1,fresh_seconds=10,stale_seconds=20)
    assert c.fresh('a')

def test_stale():
    from pyweb.services import Cache
    now=[100];c=StaleCache(Cache(),clock=lambda:now[0]);c.put('a',1,fresh_seconds=10,stale_seconds=20)
    assert (now.__setitem__(0,111) or c.stale('a'))

def test_get():
    from pyweb.services import Cache
    now=[100];c=StaleCache(Cache(),clock=lambda:now[0]);c.put('a',1,fresh_seconds=10,stale_seconds=20)
    assert c.get('a')==1

def test_forget():
    from pyweb.services import Cache
    now=[100];c=StaleCache(Cache(),clock=lambda:now[0]);c.put('a',1,fresh_seconds=10,stale_seconds=20)
    assert (c.forget('a') is None) and not c.has('a')

def test_read_many():
    from pyweb.services import Cache
    now=[100];c=StaleCache(Cache(),clock=lambda:now[0]);c.put('a',1,fresh_seconds=10,stale_seconds=20)
    assert c.read_many(['a','b'])=={'a':('fresh',1),'b':('miss',None)}

def test_get_many():
    from pyweb.services import Cache
    now=[100];c=StaleCache(Cache(),clock=lambda:now[0]);c.put('a',1,fresh_seconds=10,stale_seconds=20)
    assert c.get_many(['a','b'])=={'a':1,'b':None}

def test_remember():
    from pyweb.services import Cache
    now=[100];c=StaleCache(Cache(),clock=lambda:now[0]);c.put('a',1,fresh_seconds=10,stale_seconds=20)
    assert c.remember('a',lambda:5,fresh_seconds=10,stale_seconds=20)==1

def test_refresh_many():
    from pyweb.services import Cache
    now=[100];c=StaleCache(Cache(),clock=lambda:now[0]);c.put('a',1,fresh_seconds=10,stale_seconds=20)
    assert c.refresh_many({'b':lambda:2},fresh_seconds=10,stale_seconds=20)=={'b':2}
