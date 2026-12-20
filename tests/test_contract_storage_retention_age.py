from pyweb.contract_storage_retention_age import *

def test_contract_1():
    assert object_age(10,30)==20

def test_contract_2():
    assert retention_expiry(10,30)==40

def test_contract_3():
    assert retention_elapsed(10,40,30)

def test_contract_4():
    assert retention_remaining(10,30,30)==10

def test_contract_5():
    assert expired_objects({'a':10,'b':30},40,20)==('a',)
