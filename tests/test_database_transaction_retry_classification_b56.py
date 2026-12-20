import pytest
from sqlalchemy.exc import OperationalError
from pyweb.database_transaction_retry_classification import retryable_transaction_error as retry,transaction_retry_reason as reason
def error(code=None,legacy=None,invalid=False):
    exc=Exception('private');exc.sqlstate=code;exc.pgcode=legacy
    return OperationalError('statement',{},exc,connection_invalidated=invalid)

def test_contract_1():
    assert reason(error('40001'))=='serialization_failure'

def test_contract_2():
    assert reason(error('40P01'))=='deadlock'

def test_contract_3():
    assert retry(error('40001'))

def test_contract_4():
    assert not retry(error('40001',invalid=True))

def test_contract_5():
    assert reason(error(legacy='40P01'))=='deadlock'

def test_contract_6():
    assert not retry(error('55P03'))

def test_contract_7():
    assert reason(error('55P03'),retry_lock_unavailable=True)=='lock_unavailable'

def test_contract_8():
    assert not retry(error('23505'),retry_lock_unavailable=True)

def test_contract_9():
    assert not retry(ValueError())

def test_contract_10():
    with pytest.raises(ValueError):retry(error('40001'),retry_lock_unavailable=1)
