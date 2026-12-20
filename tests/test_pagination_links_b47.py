import pytest
from pyweb.pagination_links import page_url,page_window
def test_contract_1():
    assert page_url('/a?x=1&page=2',3)=='/a?x=1&page=3'

def test_contract_2():
    assert page_url('/a?p=2',3,'p')=='/a?p=3'

def test_contract_3():
    assert page_url('/a?x=&x=2',1)=='/a?x=&x=2&page=1'

def test_contract_4():
    assert page_window(1,3)==[1,2,3]

def test_contract_5():
    assert page_window(5,10,0)==[5]

def test_contract_6():
    with pytest.raises(ValueError):page_url('/a',True)

def test_contract_7():
    with pytest.raises(ValueError):page_url('/a',1,'')

def test_contract_8():
    with pytest.raises(ValueError):page_url('/a',1,'bad key')

def test_contract_9():
    with pytest.raises(ValueError):page_window(True,3)

def test_contract_10():
    with pytest.raises(ValueError):page_url('/a'+chr(10),1)
