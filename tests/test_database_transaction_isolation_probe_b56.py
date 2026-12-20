import pytest
from contextlib import contextmanager
from types import SimpleNamespace
from itertools import repeat
from pyweb.database_transaction_isolation_probe import isolation_level,require_isolation as require
def db(level='READ COMMITTED'):
    @contextmanager
    def connect():yield SimpleNamespace(get_isolation_level=lambda:level)
    return SimpleNamespace(engine=SimpleNamespace(connect=connect))

def test_contract_1():
    assert isolation_level(db())=='READ COMMITTED'

def test_contract_2():
    assert require(db(),['READ COMMITTED'])=='READ COMMITTED'

def test_contract_3():
    assert require(db(),['read committed'],normalize=True)=='READ COMMITTED'

def test_contract_4():
    assert require(db(),[' READ  COMMITTED '],normalize=True)=='READ COMMITTED'

def test_contract_5():
    with pytest.raises(RuntimeError):require(db(),['read committed'])

def test_contract_6():
    with pytest.raises(RuntimeError):require(db(),[])

def test_contract_7():
    with pytest.raises(RuntimeError):isolation_level(db(' '))

def test_contract_8():
    with pytest.raises(ValueError):require(db(),'READ COMMITTED')

def test_contract_9():
    with pytest.raises(ValueError):require(db(),repeat('READ COMMITTED'))

def test_contract_10():
    with pytest.raises(ValueError):require(db(),['READ COMMITTED'],normalize=1)
