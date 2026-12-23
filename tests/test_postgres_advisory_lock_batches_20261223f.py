import pytest
from unittest.mock import Mock,MagicMock
from pyweb import db_advisory_lock_session as m
def session():
    s=MagicMock();s.in_transaction.return_value=True;s.get_bind.return_value.dialect.name='postgresql';s.execute.return_value.scalar_one.return_value=True;return s

def test_advisory_identity():
    with pytest.raises(ValueError):m.advisory_identity('a\x00b','c')

def test_advisory_lock_selection():
    assert len(m.advisory_lock_selection('orders',['1','2']))==2

def test_require_advisory_transaction():
    s=session();s.in_transaction.return_value=False
    with pytest.raises(RuntimeError):m.require_advisory_transaction(s)

def test_try_shared_transaction_lock():
    assert m.try_shared_transaction_lock(session(),'a','b')

def test_require_transaction_lock():
    assert m.require_transaction_lock(session(),'a','b') is not None

def test_try_transaction_lock_batch():
    s=session();assert m.try_transaction_lock_batch(s,'a',['1','2']);assert s.execute.call_count==2

def test_require_transaction_lock_batch():
    s=session();s.execute.return_value.scalar_one.return_value=False
    with pytest.raises(RuntimeError):m.require_transaction_lock_batch(s,'a',['1'])

def test_locked_transaction():
    with pytest.raises(TypeError):m.locked_transaction(None,'a',['1'],None)

def test_advisory_lock_dependency():
    assert callable(m.advisory_lock_dependency(None,'a',['1']))

def test_advisory_lock_plan():
    assert m.advisory_lock_plan('a',['1'],shared=True)['mode']=='shared'
