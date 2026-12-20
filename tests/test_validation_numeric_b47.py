import pytest
from decimal import localcontext
from pyweb.validation_numeric import multiple_of,even,odd
def test_contract_1():
    assert multiple_of('0.3','0.1')

def test_contract_2():
    assert not multiple_of('0.31','0.1')

def test_contract_3():
    assert multiple_of('-0.3','0.1')

def test_contract_4():
    assert multiple_of('0','0.2')

def test_contract_5():
    with pytest.raises(ValueError):multiple_of(1,0)

def test_contract_6():
    with pytest.raises(ValueError):multiple_of(1,-1)

def test_contract_7():
    with localcontext() as c:
        c.prec=2
        assert multiple_of('12345678901234567890',10)

def test_contract_8():
    with localcontext() as c:
        c.prec=2
        assert even('12345678901234567890')

def test_contract_9():
    assert odd('-12345678901234567891') and not odd('1.5')

def test_contract_10():
    with pytest.raises(ValueError):multiple_of('1e10001',1)
