from pyweb.contract_storage_object_version import *

def test_contract_1():
    assert latest_version([1,3,2])==3

def test_contract_2():
    assert oldest_version([1,3,2])==1

def test_contract_3():
    assert next_version([1,3,2])==4

def test_contract_4():
    assert retained_versions([1,3,2],2)==(2,3)

def test_contract_5():
    assert expired_versions([1,3,2],2)==(1,)
