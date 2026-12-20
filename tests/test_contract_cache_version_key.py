from pyweb.contract_cache_version_key import *

def test_contract_1():
    assert versioned_key('a',1,['x']) == versioned_key('a',1,('x',))

def test_contract_2():
    assert versioned_key('a',1,['x']) != versioned_key('a',2,['x'])

def test_contract_3():
    assert versioned_key('a',1,['x']) != versioned_key('b',1,['x'])

def test_contract_4():
    assert versioned_key('a',1,['1']) != versioned_key('a',1,[1])

def test_contract_5():
    assert versioned_key('a',1,['a:b','c']) != versioned_key('a',1,['a','b:c'])
