from pyweb.contract_queue_lease_window import *
from datetime import date

def test_contract_1():
    assert lease_expiry(10,5)==15

def test_contract_2():
    assert not lease_active(15,15)

def test_contract_3():
    assert lease_remaining(16,15)==0

def test_contract_4():
    assert lease_renewal(10,15,10)==20

def test_contract_5():
    assert lease_renewal_due(14,15,2)
