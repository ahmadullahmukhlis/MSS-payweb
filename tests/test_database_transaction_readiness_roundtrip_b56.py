import pytest
from contextlib import contextmanager
from types import SimpleNamespace
from pyweb.database_transaction_readiness_roundtrip import transaction_ready
class DB:
    def __init__(self,values):self.values=iter(values);self.calls=0
    @contextmanager
    def transaction(self):
        self.calls+=1;v=next(self.values)
        if isinstance(v,Exception):raise v
        yield SimpleNamespace(scalar=lambda _:v)
        if v==2:raise RuntimeError('commit')

def test_contract_1():
    assert transaction_ready(DB([1]))

def test_contract_2():
    assert not transaction_ready(DB([0]))

def test_contract_3():
    assert not transaction_ready(DB([RuntimeError()]))

def test_contract_4():
    d=DB([0,1]);assert transaction_ready(d,attempts=2) and d.calls==2

def test_contract_5():
    d=DB([RuntimeError(),1]);assert transaction_ready(d,attempts=2) and d.calls==2

def test_contract_6():
    d=DB([1,0]);assert transaction_ready(d,attempts=2) and d.calls==1

def test_contract_7():
    assert not transaction_ready(DB([2]))

def test_contract_8():
    assert not transaction_ready(DB([0,0]),attempts=2)

def test_contract_9():
    with pytest.raises(ValueError):transaction_ready(DB([]),attempts=True)

def test_contract_10():
    with pytest.raises(ValueError):transaction_ready(DB([]),attempts=6)
