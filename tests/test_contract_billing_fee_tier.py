from pyweb.contract_billing_fee_tier import *

def test_contract_1():
    assert tier_breakdown(150,[(100,1000),(200,2000)])==((100,1000,10),(50,2000,10))

def test_contract_2():
    assert tier_fee(150,[(100,1000),(200,2000)])==20

def test_contract_3():
    assert tier_net(150,[(100,1000),(200,2000)])==130

def test_contract_4():
    assert tier_gross(150,[(100,1000),(200,2000)])==170

def test_contract_5():
    assert active_tiers(100,[(100,1000),(200,2000)])==1
