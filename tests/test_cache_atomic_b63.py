import pytest
from itertools import repeat
from unittest.mock import Mock
from pyweb.cache_atomic import AtomicCache
def setup():
    client=Mock();return AtomicCache(client).tags('orders'),client

def test_contract_1():
    c,m=setup();m.delete.return_value=2;assert c.forget_many(['a','b','a'])==2;m.delete.assert_called_once_with(c._key('a'),c._key('b'))

def test_contract_2():
    c,m=setup();assert c.forget_many([])==0;m.delete.assert_not_called()

def test_contract_3():
    c,m=setup()
    with pytest.raises(ValueError):c.forget_many(['a',''])
    m.delete.assert_not_called()

def test_contract_4():
    c,m=setup()
    with pytest.raises(ValueError):c.forget_many(repeat('a'))

def test_contract_5():
    c,m=setup()
    with pytest.raises(ValueError):c.forget_many('a')

def test_contract_6():
    c,m=setup();m.eval.return_value=b'null';assert c.get('a','missing') is None

def test_contract_7():
    c,m=setup();m.eval.return_value=None;assert c.get('a','missing')=='missing'

def test_contract_8():
    c,m=setup();m.eval.return_value='NaN'
    with pytest.raises(ValueError):c.get('a')

def test_contract_9():
    c,m=setup();m.eval.return_value=b'x'*1048577
    with pytest.raises(ValueError):c.get('a')

def test_contract_10():
    c,m=setup()
    with pytest.raises(ValueError):c.forget_many(['a'+chr(127)])
