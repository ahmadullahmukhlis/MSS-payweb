from pyweb.cache_bounded_lru import *

def test_feature_1():
    C=ExpiringLRU(2,clock=lambda:0)
    assert expiry_batch(C,[('a',1)],10)==()

def test_feature_2():
    C=ExpiringLRU(2,clock=lambda:0)
    assert expiry_peek(C,'a','x')=='x'

def test_feature_3():
    C=ExpiringLRU(2,clock=lambda:0)
    assert expiry_get_many(C,['a'],0)=={'a':0}

def test_feature_4():
    C=ExpiringLRU(2,clock=lambda:0)
    assert expiry_delete_many(C,['a'])==0

def test_feature_5():
    C=ExpiringLRU(2,clock=lambda:0)
    assert expiry_remaining(C)==2

def test_feature_6():
    C=ExpiringLRU(2,clock=lambda:0)
    assert expiry_ttl_inventory(C)=={}

def test_feature_7():
    C=ExpiringLRU(2,clock=lambda:0)
    assert expiry_resize(C,1)==()

def test_feature_8():
    C=ExpiringLRU(2,clock=lambda:0)
    assert not expiry_compare_exchange(C,'a',1,2,10)

def test_feature_9():
    C=ExpiringLRU(2,clock=lambda:0)
    assert expiry_pop_oldest(C) is None

def test_feature_10():
    C=ExpiringLRU(2,clock=lambda:0)
    assert expiry_clear(C)==0
