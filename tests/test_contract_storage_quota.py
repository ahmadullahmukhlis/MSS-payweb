from pyweb.contract_storage_quota import *

def test_contract_1():
    assert quota_remaining(30,100)==70

def test_contract_2():
    assert quota_exceeded(101,100)

def test_contract_3():
    assert upload_fits(30,100,70)

def test_contract_4():
    assert quota_percent(25,100)==25

def test_contract_5():
    assert projected_usage(30,20)==50
