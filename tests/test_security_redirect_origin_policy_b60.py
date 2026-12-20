import pytest
from itertools import repeat
from pyweb.security_redirect_origin_policy import RedirectPolicy as C
def p():return C(['https://example.test'])

def test_contract_1():
    assert p().validate('https://example.test/a?x=1')

def test_contract_2():
    assert p().validate('https://EXAMPLE.test:443/a')

def test_contract_3():
    with pytest.raises(ValueError):p().validate('https://example.test:0')

def test_contract_4():
    with pytest.raises(ValueError):p().validate('https://example.test:')

def test_contract_5():
    with pytest.raises(ValueError):p().validate('https://%65xample.test')

def test_contract_6():
    with pytest.raises(ValueError):p().validate('https://user@example.test')

def test_contract_7():
    with pytest.raises(ValueError):p().validate('https://example.test:444')

def test_contract_8():
    with pytest.raises(ValueError):C(['https://example.test?'])

def test_contract_9():
    with pytest.raises(ValueError):C(repeat('https://example.test'))

def test_contract_10():
    with pytest.raises(ValueError):C([])
