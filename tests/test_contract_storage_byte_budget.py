from pyweb.contract_storage_byte_budget import *
import pytest
def reject(fn):
    with pytest.raises(ValueError):
        fn()
    return True

def test_contract_1():
    assert list(bounded_bytes([],max_bytes=0))==[]

def test_contract_2():
    assert list(bounded_bytes([b'a',b'b'],max_bytes=2))==[b'a',b'b']

def test_contract_3():
    assert list(bounded_bytes([b''],max_bytes=0))==[b'']

def test_contract_4():
    assert reject(lambda:list(bounded_bytes([b'ab'],max_bytes=1)))

def test_contract_5():
    assert reject(lambda:list(bounded_bytes([b'',b''],max_bytes=0,max_chunks=1)))
