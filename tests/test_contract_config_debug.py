from pyweb.contract_config_debug import *

def test_contract_1():
    assert resolve_debug(None) is False

def test_contract_2():
    assert resolve_debug(None,True) is True

def test_contract_3():
    assert resolve_debug(' TRUE ') is True

def test_contract_4():
    assert resolve_debug('0') is False

def test_contract_5():
    assert resolve_debug('false') is False
