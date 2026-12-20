from pyweb.contract_cache_expiry_tools import *

def test_contract_1():
    assert expires_at(10,20)==30

def test_contract_2():
    assert remaining_ttl(40,30)==0

def test_contract_3():
    assert is_expired(30,30)

def test_contract_4():
    assert capped_expiry(10,20,5)==15

def test_contract_5():
    assert refresh_due(10,15,5)
