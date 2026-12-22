from pyweb import cache_bounded_lru as m
import pytest
def cache():
    c=m.ExpiringLRU(3,clock=lambda:10)
    c.put('a',1,5)
    return c

def test_expiry_inventory():
    assert cache().expiry_inventory()=={'a':5}

def test_remaining_capacity():
    assert cache().remaining_capacity()==2

def test_peek():
    assert cache().peek('a')==1

def test_get_many():
    assert cache().get_many(['a','b'])=={'a':1,'b':None}

def test_put_many():
    assert cache().put_many([('b',2)],ttl=5)==()

def test_forget_many():
    assert cache().forget_many(['a','b'])==1

def test_expiring_keys():
    assert cache().expiring_keys(5)==('a',)

def test_resize():
    assert cache().resize(1)==()

def test_clear():
    assert cache().clear()==1

def test_require_live():
    assert cache().require_live('a')==1

def test_expired_batch():
    now=[0];c=m.ExpiringLRU(2,clock=lambda:now[0]);c.put_many([('a',1),('b',2)],ttl=2);now[0]=2
    assert c.expiry_inventory()=={} and c.remaining_capacity()==2
