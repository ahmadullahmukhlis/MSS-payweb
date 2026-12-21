from pyweb.cache_versioned_payload_adapter import VersionedPayloadCache

def test_classify():
    from pyweb.services import Cache
    c=VersionedPayloadCache(Cache(),2)
    c.put('a', 1, ttl=60)
    assert c.classify('a')=='current'

def test_current_keys():
    from pyweb.services import Cache
    c=VersionedPayloadCache(Cache(),2)
    c.put('a', 1, ttl=60)
    assert c.current_keys(['a','b'])==['a']

def test_older_keys():
    from pyweb.services import Cache
    c=VersionedPayloadCache(Cache(),2)
    c.put('a', 1, ttl=60)
    assert c.older_keys(['a','b'])==[]

def test_future_keys():
    from pyweb.services import Cache
    c=VersionedPayloadCache(Cache(),2)
    c.put('a', 1, ttl=60)
    assert c.future_keys(['a','b'])==[]

def test_missing_keys():
    from pyweb.services import Cache
    c=VersionedPayloadCache(Cache(),2)
    c.put('a', 1, ttl=60)
    assert c.missing_keys(['a','b'])==['b']

def test_require():
    from pyweb.services import Cache
    c=VersionedPayloadCache(Cache(),2)
    c.put('a', 1, ttl=60)
    assert c.require('a')==1

def test_unpack():
    from pyweb.services import Cache
    c=VersionedPayloadCache(Cache(),2)
    c.put('a', 1, ttl=60)
    assert c.unpack({'schema':2,'data':5})==5

def test_get_or_load():
    from pyweb.services import Cache
    c=VersionedPayloadCache(Cache(),2)
    c.put('a', 1, ttl=60)
    assert c.get_or_load('a',lambda:9)==1

def test_migration_report():
    from pyweb.services import Cache
    c=VersionedPayloadCache(Cache(),2)
    c.put('a', 1, ttl=60)
    assert c.migration_report(['a','b'])['missing']==['b']

def test_require_current():
    from pyweb.services import Cache
    c=VersionedPayloadCache(Cache(),2)
    c.put('a', 1, ttl=60)
    assert c.require_current(['a'])=={'a':1}
