import pytest
from unittest.mock import Mock
from pyweb import query_locking as m
@pytest.fixture
def q():
    q=Mock();q.session.get_bind.return_value.dialect.name='postgresql';q.session.in_transaction.return_value=True
    return q

def test_lock_dialect(q):
    assert m.lock_dialect(q)=='postgresql'

def test_lock_policy(q):
    with pytest.raises(ValueError):m.lock_policy(nowait=True,skip_locked=True)

def test_lock_require_transaction(q):
    q.session.in_transaction.return_value=False
    with pytest.raises(RuntimeError):m.lock_require_transaction(q)

def test_lock_with_policy(q):
    m.lock_with_policy(q,mode='key-share');assert q.statement.with_for_update.call_args.kwargs['key_share'] is True

def test_lock_selected_keys(q):
    with pytest.raises(ValueError):m.lock_selected_keys(q,[])

def test_lock_first_checked(q):
    q._new.return_value.first.return_value=None
    with pytest.raises(LookupError):m.lock_first_checked(q)

def test_lock_bounded_rows(q):
    with pytest.raises(ValueError):m.lock_bounded_rows(q,limit=0)

def test_lock_exact_count(q):
    q._new.return_value.limit.return_value.get.return_value=[]
    with pytest.raises(LookupError):m.lock_exact_count(q,1)

def test_lock_apply(q):
    q._new.return_value.limit.return_value.get.return_value=[2,3];assert m.lock_apply(q,lambda v:v*2)==(4,6)

def test_lock_identity_order(q):
    q.session.in_transaction.return_value=False
    with pytest.raises(RuntimeError):m.lock_identity_order(q)
