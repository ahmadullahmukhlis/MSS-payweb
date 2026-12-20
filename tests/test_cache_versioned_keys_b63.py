import pytest
from itertools import repeat
from pyweb.services import Cache
from pyweb.cache_versioned_keys import VersionedCache
def setup():return VersionedCache(Cache(),'app','1')

def test_contract_1():
    c=setup();c.put('x',None);assert c.get('x','missing') is None

def test_contract_2():
    c=setup();c.put('x',1);assert c.with_version('2').get('x') is None

def test_contract_3():
    c=setup();assert c.with_version('1').key('x')==c.key('x')

def test_contract_4():
    c=setup();c.put('x',1);c.put('y',2);assert c.forget_many(['x','y','x'])==2 and c.get('x') is None and c.get('y') is None

def test_contract_5():
    c=setup();c.put('x',1);c.with_version('2').put('x',2);c.forget_many(['x']);assert c.with_version('2').get('x')==2

def test_contract_6():
    c=setup();c.put('x',1)
    with pytest.raises(ValueError):c.forget_many(['x',''])
    assert c.get('x')==1

def test_contract_7():
    assert setup().forget_many([])==0

def test_contract_8():
    with pytest.raises(ValueError):setup().forget_many(repeat('x'))

def test_contract_9():
    with pytest.raises(ValueError):setup().key('x'*1025)

def test_contract_10():
    with pytest.raises(ValueError):setup().with_version('bad'+chr(10))
