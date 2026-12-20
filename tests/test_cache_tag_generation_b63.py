import pytest
from itertools import repeat
from pyweb.services import Cache
from pyweb.cache_tag_generation import TaggedCache
def setup():return TaggedCache(Cache())

def test_contract_1():
    c=setup();c.put(['a','b'],'x',1);assert c.get(['b','a'],'x')==1

def test_contract_2():
    c=setup();c.put(['a'],'x',1);c.put(['b'],'x',2);assert c.invalidate_many(['a','b','a'])==2 and c.get(['a'],'x') is None and c.get(['b'],'x') is None

def test_contract_3():
    c=setup();c.put(['a'],'x',1);c.put(['b'],'x',2);c.invalidate_many(['a']);assert c.get(['b'],'x')==2

def test_contract_4():
    c=setup();c.put(['a'],'x',1)
    with pytest.raises(ValueError):c.invalidate_many(['a',''])
    assert c.get(['a'],'x')==1

def test_contract_5():
    with pytest.raises(ValueError):setup().get(repeat('a'),'x')

def test_contract_6():
    with pytest.raises(ValueError):setup().get('a','x')

def test_contract_7():
    with pytest.raises(ValueError):setup().put(['a'],'x',1,ttl=True)

def test_contract_8():
    with pytest.raises(ValueError):setup().invalidate('a'+chr(10))

def test_contract_9():
    with pytest.raises(ValueError):setup().get(['a'],'')

def test_contract_10():
    c=setup();c.put(['a'],'x',None);assert c.get(['a'],'x','missing') is None
