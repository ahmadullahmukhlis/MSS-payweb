from pyweb.cache_namespace_service_adapter import NamespacedCache
from pyweb.services import Cache
import pytest
def cache():
    c=NamespacedCache(Cache(),'test')
    c.put('a',1);c.put('b',None);return c

def test_present_keys():
    assert cache().present_keys(['a','b','c'])==('a','b')

def test_missing_keys():
    assert cache().missing_keys(['a','c'])==('c',)

def test_contains_all():
    assert cache().contains_all(['a','b'])

def test_contains_any():
    assert cache().contains_any(['c','a'])

def test_require_many():
    assert cache().require_many(['a','b'])=={'a':1,'b':None}

def test_ttl_many():
    assert set(cache().ttl_many(['a','b']))=={'a','b'}

def test_touch_many():
    assert cache().touch_many(['a','c'],120)=={'a':True,'c':False}

def test_pull_many():
    assert cache().pull_many(['a','c'],0)=={'a':1,'c':0}

def test_add_many():
    assert cache().add_many({'a':2,'c':3})=={'a':False,'c':True}

def test_replace_many():
    assert cache().replace_many({'a':2,'c':3})=={'a':True,'c':False}

def test_namespace_isolation():
    c=cache();c.child('other').put('a',9)
    assert c.get('a')==1
    assert c.child('other').get('a')==9
