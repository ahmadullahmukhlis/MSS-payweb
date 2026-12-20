import pytest
from itertools import repeat
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from pyweb.services import Cache
from pyweb.cache_transactional_invalidation import invalidate_after_commit as register
@pytest.fixture
def data():
    engine=create_engine('sqlite://')
    with Session(engine) as s:yield s,Cache()
    engine.dispose()

def test_contract_1(data):
    s,c=data;c.put('a',1)
    with s.begin():register(s,c,['a']);assert c.get('a')==1
    assert c.get('a') is None

def test_contract_2(data):
    s,c=data;c.put('a',1)
    with pytest.raises(RuntimeError):
        with s.begin():register(s,c,['a']);raise RuntimeError()
    assert c.get('a')==1

def test_contract_3(data):
    s,c=data;c.put('a',1)
    with s.begin():register(s,c,['a'])
    c.put('a',2)
    with s.begin():pass
    assert c.get('a')==2

def test_contract_4(data):
    s,c=data;c.put('a',1)
    with s.begin():
        register(s,c,['a'])
        with s.begin_nested():pass
        assert c.get('a')==1
    assert c.get('a') is None

def test_contract_5(data):
    s,c=data;c.put('a',1)
    with s.begin():detach=register(s,c,['a']);detach();detach()
    assert c.get('a')==1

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
        with pytest.raises(ValueError):register(s,c,'abc')

def test_contract_10(data):
    s,c=data
    with s.begin():
        with s.begin_nested():
            with pytest.raises(RuntimeError):register(s,c,['a'])
