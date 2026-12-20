from pyweb.contract_release_version_order import *
import pytest

def reject(fn):
    with pytest.raises(ValueError):
        fn()
    return True

def test_contract_1():
    assert compare_release('1.10.0','1.2.0')==1

def test_contract_2():
    assert compare_release('1.0.0','2.0.0')==-1

def test_contract_3():
    assert compare_release('1.2.3','1.2.3')==0

def test_contract_4():
    assert reject(lambda:compare_release('01.2.3','1.2.3'))

def test_contract_5():
    assert reject(lambda:compare_release('1.2.3rc1','1.2.3'))
