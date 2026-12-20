import pytest
from contextlib import contextmanager
from types import SimpleNamespace
from pyweb.database_transaction_commit_visibility import verify_commit_visibility as verify
class DB:
    def __init__(self):self.calls=[];self.value=None
    @contextmanager
    def transaction(self):
        s=SimpleNamespace(db=self);self.calls.append(s);yield s
def write(s):s.db.value='ABC'
def read(s):return s.db.value

def test_contract_1():
    assert verify(DB(),write,read,expected='ABC')=='ABC'

def test_contract_2():
    assert verify(DB(),write,read,expected='abc',compare=lambda a,b:a.lower()==b)=='ABC'

def test_contract_3():
    with pytest.raises(AssertionError):verify(DB(),write,read,expected='wrong')

def test_contract_4():
    d=DB();verify(d,write,read,expected='ABC');assert len(d.calls)==2 and d.calls[0] is not d.calls[1]

def test_contract_5():
    d=DB()
    with pytest.raises(TypeError):verify(d,write,read,expected='ABC',compare=None)
    assert not d.calls

def test_contract_6():
    with pytest.raises(TypeError):verify(DB(),write,read,expected='ABC',compare=lambda a,b:1)

def test_contract_7():
    d=DB()
    with pytest.raises(TypeError):verify(d,None,read,expected=None)
    assert not d.calls

def test_contract_8():
    d=DB()
    with pytest.raises(TypeError):verify(d,write,None,expected=None)
    assert not d.calls

def test_contract_9():
    def fail(s):raise KeyError('write')
    d=DB()
    with pytest.raises(KeyError):verify(d,fail,read,expected=None)
    assert len(d.calls)==1

def test_contract_10():
    assert verify(DB(),lambda s:None,read,expected=None) is None
