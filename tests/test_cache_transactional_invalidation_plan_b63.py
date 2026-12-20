import pytest
from itertools import repeat
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from pyweb.services import Cache
from pyweb.cache_transactional_invalidation_plan import invalidate_after_commit as register
@pytest.fixture
def data():
    e=create_engine('sqlite://')
    with Session(e) as s:yield s,Cache()
    e.dispose()

def test_contract_1(data):
    s,c=data;c.put('a',1)
    with s.begin():register(s,c,['a'])
    assert c.get('a') is None

def test_contract_2(data):
    s,c=data;c.put('a',1)
    with pytest.raises(ValueError):
        with s.begin():register(s,c,['a']);raise ValueError()
    assert c.get('a')==1

def test_contract_3(data):
    s,c=data;c.put('a',1)
    with s.begin():cancel=register(s,c,['a']);cancel();cancel()
    assert c.get('a')==1

def test_contract_4(data):
    s,c=data;c.put('a',1)
    with s.begin():
        register(s,c,['a'])
        with s.begin_nested():pass
        assert c.get('a')==1
    assert c.get('a') is None

def test_contract_5(data):
    s,c=data;c.put('a',1)
    with s.begin():register(s,c,['a'])
    c.put('a',2)
    with s.begin():pass
    assert c.get('a')==2

def test_contract_6(data):
    s,c=data;c.put('a',1);c.put('b',2)
    with s.begin():register(s,c,['a','b','a'])
    assert c.get('a') is None and c.get('b') is None

def test_contract_7(data):
    s,c=data
    with pytest.raises(RuntimeError):register(s,c,['a'])

def test_contract_8(data):
    s,c=data
    with s.begin():
        with pytest.raises(ValueError):register(s,c,repeat('a'))

def test_contract_9(data):
    s,c=data
    with s.begin():
        with pytest.raises(ValueError):register(s,c,'a')

def test_contract_10(data):
    s,c=data
    with s.begin():
        with pytest.raises(ValueError):register(s,c,['a',''])
